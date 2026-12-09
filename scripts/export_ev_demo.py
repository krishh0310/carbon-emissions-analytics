"""Export the standalone Maharashtra EV walkthrough from trained artifacts."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.cache import MANIFEST, PROCESSED, ROOT, sha256
from src.data.reference import STATE_CODES
from src.scenarios import EF_FUEL, ETA_EV, Params, apply, state_structure
from src.train.coverage import require_sector_coverage


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/models.yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "frontend/src/demo/ev_snapshot.json")
    parser.add_argument("--model", help="Override the default minimum validation h5 reconciled MASE model")
    args = parser.parse_args()

    registry = args.results / "sector_registry.json"
    forecasts = args.results / "forecasts_sector.parquet"
    entries = json.loads(registry.read_text())
    model = args.model or min(entries, key=lambda name: entries[name]["metrics"]["val_reconciled_mase_h5"])
    state_history = PROCESSED / "india_states_panel.parquet"
    sector_history = PROCESSED / "india_states_sector_panel.parquet"
    history = pd.read_parquet(sector_history)
    cutoff = int(history.year.max())
    fc = pd.read_parquet(forecasts)
    fc = fc[fc.model == model].copy()
    require_sector_coverage(fc, list(STATE_CODES), cutoff)
    fc["p50"] = fc.p50_reconciled.fillna(fc.p50)
    code = "IN-MH"
    sectors = ["POWER", "TRANSPORT"]
    fc = fc[fc.state_code.eq(code) & fc.sector.isin(sectors)]
    structure = state_structure()
    road, grid = structure.loc[code, ["road_share", "grid_ef"]]
    if not (np.isfinite(road) and np.isfinite(grid)):
        raise ValueError("Maharashtra walkthrough requires an observed road share and grid factor")
    states = pd.read_parquet(state_history)
    cea_year = int(states.loc[states.state_code.eq(code) & states.grid_emission_factor.notna(), "year"].max())

    # Store the engine's linear response per percentage point of final-year EV activity.
    result = apply(fc, Params(ev_share_pct=1), structure)
    end = result[result.year.eq(result.year.max())].set_index("sector")
    files = (state_history, sector_history, forecasts, registry, args.config)
    checksums = {p.name: sha256(p) for p in files}
    if MANIFEST.exists():
        checksums["raw_manifest.json"] = sha256(MANIFEST)
    content = {
        "id": f"mh-ev-2024-{checksums[forecasts.name][:12]}",
        "training_run": entries[model]["version"],
        "model": model,
        "cutoff": cutoff,
        "year": int(result.year.max()),
        "cea_fiscal_year_start": cea_year,
        "road_share": float(road),
        "grid_factor": float(grid),
        "fuel_factor": EF_FUEL,
        "ev_efficiency_ratio": ETA_EV,
        "sensitivity": 0.2,
        "power_baseline": float(end.loc["POWER", "p50"]),
        "transport_baseline": float(end.loc["TRANSPORT", "p50"]),
        "power_per_pp": float(end.loc["POWER", "delta_mt"]),
        "transport_per_pp": float(end.loc["TRANSPORT", "delta_mt"]),
        "sha256": checksums,
    }
    args.output.write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")
    print(content["id"], model, content["year"])


if __name__ == "__main__":
    main()
