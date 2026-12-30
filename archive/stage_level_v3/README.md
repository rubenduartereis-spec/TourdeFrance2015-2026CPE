# Parked: the stage-level layer (v3)

Nothing in this folder is used by the dashboard. It holds the first version of the project, which scored every rider on every stage and built a landscape, a terrain fingerprint, career lines and a three-weeks view from those stage percentiles. It was parked on 2026-12-10 under the **uniform-data rule** (`docs/DECISIONS.md`, D-20): the dashboard may only show a category that exists for all 12 editions and for every rider shown. Stage-level classifications exist only for 2015–2019 and 2025, and ages and nationalities only for some editions, so those views were removed rather than shown with gaps.

## What is here
| Path | What |
|---|---|
| `src/build_v3.py` | source-layered pipeline: legacy stage tables, the 2025 repository and optional local imports into one stage table with percentiles, ages and finish types |
| `src/tdfmetrics.py`, `src/validate_metrics.py` | rider metrics (level, consistency, peak, specialisation, fade/build) and the REML reference model with its validation |
| `tools/label_sensitivity.py` | how much the terrain labels move the rider profiles |
| `docs/METHODOLOGY_stage_level.md`, `docs/validation/` | method and validation outputs of that layer (the validation files keep their original Portuguese names, glossary in `docs/validation/README.md`) |
| `tests/run_tests_v3.py`, `tests/smoke_dashboard_v3.py` | the tests of that layer; they no longer match the active tree |
| `index_v3.html` | the last page of that layer |
| `data/raw/` (private, git-ignored) | `tdf_2015_2019_stage_results.csv`, `2025_individual_results.csv`, `2025_riders.csv` (contains birth dates): inputs that only this layer reads |

## When to revive it
Revive it only when **all 12 editions** have stage-level data, so that every view stays uniform. That needs the owner's local LeTourDataSet run for 2020–2024 and 2026 (`docs/LOCAL_DATA_RUN.md`), and ages or nationalities for every rider (for example from Wikidata) if those categories are to come back. Until then the dashboard shows only what is common to all editions.

## How
1. Copy `src/*.py` and `tools/*.py` back into the active `src/` and `tools/`, copy `data/raw/*` into `data/raw/`, and create `data/processed/`.
2. `python src/stage_types.py`, then `python src/build_v3.py` (also needs `scipy` for the REML model).
3. The old page expects the old `data.js` layout (`D.rows`, `D.ed`); use `index_v3.html` with the data that `build_v3.py` writes, not the current `dashboard/data.js`.
4. Gate every restored view on coverage: show it only when the 12 editions all have the data.

Everything the active build needs from this layer (terrain classes, dates and rest days) already lives in `src/stage_types.py` and `src/stage_calendar.py`.
