# CarbonScope India release report

Baseline checkout `v3.1-analytics` at `52f535e`. The public walkthrough is a static build of the pinned 2024-origin, 2025–2029 snapshot. Run `make demo` and open [the local walkthrough](http://127.0.0.1:4173/demo/). GitHub Pages returned 404 and the repository had no deployment records. Publishing requires an authorized static host for `frontend/dist`. External user testing is pending.

Maharashtra’s 30% EV activity-share example in 2029 reduces modeled road emissions by **10.27 MtCO₂e** and adds **11.26 MtCO₂e** in power, for a **+0.99 MtCO₂e** net change and **109.6%** offset. Varying the grid factor by ±20% yields **-1.26 to +3.24 MtCO₂e**. The baseline uses 36.45 MtCO₂e transport and 203.82 MtCO₂e power. The calculation applies a historical CO₂ road-share ratio to forecast transport CO₂e, so the road quantity is a modeled proxy.

## CI and verification

- Hosted run [36317226105](https://github.com/krishh0310/carbon-emissions-analytics/actions/runs/36317226105) failed at backend job step 6, `mypy`, with seven diagnostics in EDGAR and sector ingestion. Ruff and the frontend build passed. The failing step skipped pytest and the Docker dependency skipped that job. The repair preserves the types associated with paired state/city grids, keeps nearest-cell indices as arrays, types sector accumulators, and fails explicitly if a required totals grid is unavailable. The workflow runs Docker independently and runs pytest after a successful dependency install even when lint or typing fails.
- The dedicated CI repair run [48248704548](https://github.com/krishh0310/carbon-emissions-analytics/actions/runs/48248704548) passed backend, frontend and Docker on commit `ac1480a`. Local `make lint test` passed 44 tests. The frontend production build and lint passed, with existing lint warnings and a large MapLibre bundle warning.
- A clean install surfaced four high-severity npm advisories. Compatible patch updates resolve the affected Router, Vite and source-map dependencies. `npm audit` reports zero advisories after the update.
- The original full state and sector smoke pipelines passed. The seed-42 full runs finished in about 1 minute for state and 11 minutes for sector on ARM CPU. Seed 43 repeats every neural evaluation without a production refit. Exact commands, versions and checksums are in the [run manifest](release-manifest.json).
- Native PostgreSQL 17/PostGIS migrations and seeding passed on an empty database. A separate clean Compose start seeded 36 states, 64 cities and the release forecasts, with healthy API, PostGIS and Redis. A container restart and the exact `make demo` command passed. Playwright exercised direct load, keyboard endpoints, reset, reload and read-only updates at 1,280 px and 390 px. Through Nginx it also verified the authenticated map timeline and pin-to-compare controls, state, sector, city, analytics, methodology, language switching, role boundaries and scenario values against the snapshot.
- Real RQ failure injection `13c3dfef-fc34-4fdf-83fa-a623f46bed8b` confirmed that a failed training step left the active model and its 1,260 forecast cells unchanged. The worker now propagates the exception so RQ records failure. A fast queued run (`32e09178-0154-4dff-977b-cb9cf68db41f`) reached publication in an isolated database. It exposed duplicate registration of untouched state models after subset training. A follow-up publication check registered one newly trained state model and ten sector models while preserving both champion IDs.

## Benchmarks

All rows are verified full-config seed-42 benchmark runs at horizon five with target years 2020–2024. State rows use 36 states × five targets. ARIMA uses 10 top training-period emitters × five targets. Sector rows use 227 of 252 material cells × five targets. Raw MAE is in MtCO₂ for state and MtCO₂e for sector. Baseline delta uses raw MASE for state and reconciled MASE for sector. Negative differences favor the model. The remaining complete-coverage models are available for administrator inspection.

| Level | Model | n | Raw MAE | Raw MASE | Reconciled MASE | Δ vs matched naïve | Seed 43 MASE¹ | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| State | tft | 180 | 6.31 | 2.65 | 2.66 | -1.37 | 3.31 | Benchmark only |
| State | seq2seq_attn | 180 | 8.61 | 3.60 | 3.61 | -0.42 | 3.64 | Benchmark only |
| State | deepar | 180 | 8.89 | 3.79 | 3.81 | -0.23 | 5.69 | Benchmark only |
| State | arima | 50 | 24.85 | 3.91 | — | -1.04 | — | Benchmark only |
| State | naive | 180 | 10.65 | 4.02 | 3.66 | +0.00 | — | Benchmark only |
| State | drift | 180 | 10.93 | 5.13 | 5.12 | +1.10 | — | Benchmark only |
| State | lstm | 180 | 15.70 | 5.52 | 5.50 | +1.50 | 2.76 | Benchmark only |
| State | lightgbm | 180 | 14.04 | 6.07 | 6.06 | +2.05 | — | Benchmark only |
| State | gru | 180 | 15.68 | 6.79 | 6.76 | +2.77 | 5.08 | Served |
| State | tcn | 180 | 10.07 | 7.05 | 7.05 | +3.03 | 2.84 | Benchmark only |
| State | ridge | 180 | 24.07 | 10.69 | 10.51 | +6.66 | — | Benchmark only |
| Sector | tcn | 1135 | 1.60 | 2.44 | 2.70 | -0.59 | 3.18 | Benchmark only |
| Sector | gru | 1135 | 1.70 | 2.75 | 2.84 | -0.45 | 2.61 | Benchmark only |
| Sector | mt_gru | 1135 | 1.67 | 3.01 | 2.90 | -0.39 | 2.64 | Benchmark only |
| Sector | mt_tft | 1135 | 1.58 | 2.68 | 2.91 | -0.37 | 2.70 | Benchmark only |
| Sector | tft | 1135 | 1.65 | 2.90 | 3.01 | -0.28 | 2.94 | Benchmark only |
| Sector | seq2seq_attn | 1135 | 1.98 | 3.40 | 3.19 | -0.10 | 2.86 | Benchmark only |
| Sector | naive | 1135 | 2.18 | 3.65 | 3.29 | +0.00 | — | Benchmark only |
| Sector | lightgbm | 1135 | 1.88 | 3.31 | 3.38 | +0.09 | — | Served |
| Sector | drift | 1135 | 2.54 | 3.79 | 3.84 | +0.55 | — | Benchmark only |
| Sector | lightgbm_sector | 1135 | 2.36 | 3.89 | 3.87 | +0.59 | — | Benchmark only |

¹ Raw for state and reconciled for sector, with the full evaluation configuration. For example, reconciled sector TCN varies from 2.70 to 3.18, and raw state GRU varies from 6.79 to 5.08.

- The previous five-year sector claims are present in the archived metrics as **2.2840 raw TFT-lite, 2.4994 reconciled TFT-lite, 3.2095 reconciled naïve**. The rerun on the same processed panel yields **2.899, 3.007, 3.287** respectively. A controlled rerun in the current environment with the old decoder, seed 42 and the same inputs yielded **2.617, 2.728, 3.238**. The old decoder therefore explains 0.282, 0.279 and 0.049 of the changes in this environment. The remaining differences from the archived metrics could not be isolated to a specific runtime or artifact-generation difference. Raw naïve stayed at 3.651, while the direct state-total TFT changed the MinT inputs.
- TCN leads sector h5 on the full retrospective cohort at 2.44 raw and 2.70 reconciled versus 3.65 and 3.29 for naïve. For origins from 2019 onward, TCN is 2.63 reconciled, LightGBM is 3.08, and drift is 3.15. During 2020, naïve beats reconciled TCN 2.95 to 3.11. The [audit CSV](forecast-audit.csv) includes matched ARIMA, COVID, and later-cohort results for horizons one through five.
- Sector LightGBM serves by full coverage and best five-year reconciled validation MASE (2.087 versus MT-TFT 2.094). It slightly trails naïve on the full-period h5 test slice. State GRU serves by lowest five-year raw validation MASE (2.048). It loses to naïve on both neural seeds in the five-year test and has poor interval coverage. State fossil forecasts are experimental for decision use.
- The audit verified 1,850 supported state forecast rows and 12,600 sector rows, with finite ordered forecast quantiles for supported rows. Production floors negative values at zero. For the served sector model, city proxies plus the state remainder reconcile to within 5.7 × 10⁻¹⁴ Mt before rounding and 1.51 × 10⁻⁵ Mt after rounding. State- and sector-aggregated point totals agree. Displayed sector LightGBM interval coverage at h5 is 61.3%. These intervals and summed bounds have limited calibration.

## Audit scope

See the [data audit](data-audit.md) for source versions, refresh paths, coverage, unverified inputs and retrospective data-vintage limits. The checked-in state projections and city proxies describe emissions estimated under documented scopes. The scenario implements a structural sensitivity calculation. A new snapshot requires rerunning the model and audit commands, exporting the demo and reseeding the full application from the same release files.

Registry candidates are evaluated against historical backtests and can become challengers. Existing candidates can be reconsidered. The worker test exercised candidate registration and challenger selection. The 14-day transition, interruption during the later publication steps, and consistency of precomputed city and insights artifacts after a model promotion remain unverified. The signed-out snapshot has no worker connection.
