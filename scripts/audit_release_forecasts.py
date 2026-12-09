"""Recompute comparable errors, interval coverage and production checks for a release run."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data import features
from src.data.cache import PROCESSED, ROOT
from src.data.reference import cities_df
from src.train import evaluate, sector_run
from src.train.city_share import allocate
from src.train.coverage import require_city_coverage, require_sector_coverage


def audit(results: Path, window: int) -> pd.DataFrame:
    records = []
    for suffix, level, w in (("", "state", features.build(window)[1]),
                              ("_sector", "state_sector", sector_run.windows(window)[1])):
        keys = ["state_code"] + (["sector"] if suffix else [])
        indices = pd.DataFrame({"state_code": np.asarray(w.codes)[w.state], "sector": np.asarray(w.sectors)[w.sector],
                                "scale": evaluate._level_scale(w)[w.unit],
                                "material": evaluate._train_mean_level(w)[w.unit] >= 0.01}).drop_duplicates(keys)
        bt = pd.read_parquet(results / f"backtest{suffix}.parquet")
        bt = bt[bt.year.between(2020, 2024)].dropna(subset=["actual", "p50"]).merge(indices, on=keys, validate="many_to_one")
        if suffix:
            bt = bt[bt.material]
        cohorts = {"reported": bt, "origin_2019_or_later": bt[bt.origin >= 2019],
                   "shock_2020": bt[bt.year == 2020], "2021_to_2024": bt[bt.year > 2020]}
        if not suffix:
            arima_codes = bt.loc[bt.model.eq("arima"), "state_code"].unique()
            cohorts["arima_top10"] = bt[bt.state_code.isin(arima_codes)]
        for cohort, view in cohorts.items():
            for (model, h), group in view.groupby(["model", "horizon"]):
                raw = (group.p50 - group.actual).abs()
                rec = (group.p50_reconciled - group.actual).abs()
                raw_inside = group.actual.between(group.p10, group.p90)
                center = group.p50_reconciled.fillna(group.p50).clip(lower=0)
                adj_low = np.minimum(group.p10.clip(lower=0), center)
                adj_high = np.maximum(group.p90, center)
                records.append({"level": level, "cohort": cohort, "model": model, "horizon": h, "n": len(group),
                                "mae_mt": raw.mean(), "mase": (raw / group.scale).mean(),
                                "rec_mae_mt": rec.mean() if model != "arima" else np.nan,
                                "rec_mase": (rec / group.scale).mean() if model != "arima" else np.nan,
                                "raw_coverage": raw_inside.mean(),
                                "displayed_coverage": group.actual.between(adj_low, adj_high).mean() if suffix else np.nan})
        fc = pd.read_parquet(results / f"forecasts{suffix}.parquet")
        supported = fc.dropna(subset=["p50"])
        assert not supported.duplicated(["model", *keys, "year"]).any()
        points = supported[["p10", "p50", "p90"]].to_numpy()
        assert np.isfinite(points).all() and (points >= 0).all() and (np.diff(points, axis=1) >= 0).all()
        if suffix:
            for _, g in fc.groupby("model"):
                require_sector_coverage(g, w.codes, int(w.origin.max()))
            reg = json.loads((results / "sector_registry.json").read_text())
            champion = min(reg, key=lambda m: reg[m]["metrics"]["val_reconciled_mase_h5"])
            champion_fc = fc[fc.model.eq(champion)]
            state = pd.read_parquet(PROCESSED / "india_states_sector_panel.parquet")
            city = pd.read_parquet(PROCESSED / "india_cities_sector_panel.parquet")
            meta = cities_df().set_index("id")
            proxy, rem = allocate(city, state, champion_fc, meta.state_code)
            require_city_coverage(proxy, meta.index.tolist(), int(w.origin.max()))
            check_city_balance(champion_fc, proxy, rem, meta)
        else:
            coverage = supported.groupby("model").size().to_dict()
            assert all(n == (50 if model == "arima" else 180) for model, n in coverage.items())
        print(f"{level}: {supported.model.nunique()} models, {len(supported)} finite ordered forecast rows")
    return pd.DataFrame(records)


def check_city_balance(fc, proxy, rem, meta) -> None:
    points = proxy.assign(state_code=proxy.city_id.map(meta.state_code))
    totals = fc.groupby(["state_code", "year"]).p50_reconciled.sum()
    remainder = rem.set_index(["state_code", "year"]).p50
    summed = points.groupby(["state_code", "year"]).p50.sum()
    max_gap = (summed.add(remainder, fill_value=0).reindex(totals.index) - totals).abs().max()
    rounded = points.assign(p50=points.p50.round(5)).groupby(["state_code", "year"]).p50.sum()
    rounded_gap = (rounded.add(remainder.round(5), fill_value=0).reindex(totals.index) - totals).abs()
    bounds = totals.index.get_level_values("state_code").map(meta.state_code.value_counts()) + 1
    assert max_gap < 1e-6 and (rounded_gap <= 0.000005 * bounds).all()
    by_sector = fc.groupby(["sector", "year"]).p50_reconciled.sum().groupby("year").sum()
    by_state = totals.groupby("year").sum()
    direct = fc.groupby("year").p50_reconciled.sum()
    np.testing.assert_allclose(by_sector, direct, atol=1e-9, rtol=0)
    np.testing.assert_allclose(by_state, direct, atol=1e-9, rtol=0)
    print(f"City plus remainder maximum gap {max_gap:.3g} Mt, rounded {rounded_gap.max():.3g} Mt")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--window", type=int, default=features.WINDOW)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/forecast-audit.csv")
    args = parser.parse_args()
    audit(args.results, args.window).to_csv(args.output, index=False, float_format="%.8g")


if __name__ == "__main__":
    main()
