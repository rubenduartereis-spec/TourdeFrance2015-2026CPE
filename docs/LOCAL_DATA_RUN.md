# Local data runs (what runs on your machine, and why)

Why local: the tables below come from letour.fr through LeTourDataSet (MIT-licensed scraper). letour.fr's terms (ASO) do not allow automated extraction or republication without authorisation, so every run is for **personal, non-commercial study only**, it runs on **your** machine, and the downloaded tables are git-ignored and must never be committed, published or shared.

## A. Refresh the uniform layer (needed for a new edition, or to re-check one)
The active dashboard reads two private tables in `data/raw/ltd/`, produced by LeTourDataSet's scraper:

| File | Columns the build reads |
|---|---|
| `gc_2015_2026.csv` | `Rank, Rider, Rider No., Team, Times, Gap, B, P, Year, Distance (km), Number of stages, ResultType, TotalSeconds, GapSeconds` (final general classification, one row per finisher) |
| `stages_2015_2026.csv` | `Year, TotalTDFDistance, Stages, Start, End, Winner of stage, Yellow Jersey, Green jersey, Polka-dot jersey, White jersey, Leader` (one row per stage) |

To refresh them, run the scraper locally, replace the two files (same columns) and rebuild:
```
python src/build_core.py            # rewrites dashboard/data.js and data/derived/*.csv, asserts 12 editions x 21 stages
python src/make_standalone.py       # dist/cycling-performance-explorer.html
python tests/run_tests.py           # data checks, including the identity audit and the reproducible build
python tests/smoke_dashboard.py     # browser checks (needs Playwright and Chromium)
```
Read the test output before trusting a rebuild. The ones most likely to need your attention after new data:
- **identity audit**: a rider spelled two ways, or two riders sharing a name. Decide by hand and add a row to `data/raw/identity_aliases.csv` (`confirmed` merges two spellings, `rejected` keeps them apart for good).
- **stage-table checks**: a stage with no winner (a team time trial, or a stage stopped by weather such as 2019 stage 19) needs a note in `data/raw/open/stage_notes.csv`.
- **route length**: the sum of the stage lengths must stay within 3 % of the planned total; a shortened stage needs a note.
A new edition also needs its stage dates, lengths and terrain in `data/raw/open/wikipedia_stages.csv` (CC BY-SA 4.0, cite the page) and its awards in `data/raw/awards_v3.csv` (cite the source in the `src_*` columns), and the tests expect 12 editions today, so edit the edition count in `src/build_core.py` and the tests on purpose.

## B. Optional: stage-by-stage rankings (only to revive the parked layer)
The parked stage-level layer (`archive/stage_level_v3/`) needs the stage-by-stage classification of every edition, which does not exist in any open table for 2020–2024 and 2026. Revive it only if all 12 editions can have it (decision D-20); read `archive/stage_level_v3/README.md` first.

1. **Prepare (once):** `git clone https://github.com/thomascamminady/LeTourDataSet ../LeTourDataSet` and `pip install aiohttp beautifulsoup4 lxml pandas requests rich` (Python 3.10 or newer; LeTourDataSet only needs to be cloned).
2. **Fetch (about 250 requests, a few minutes):** `python tools/ltd_fetch_since_2015.py --ltd ../LeTourDataSet`. It shows a notice you must accept, then asks LeTourDataSet's own scraper for editions 2015 onwards and the "Individual (Stage)" ranking only (the full `make update` would send about 14,000 requests). It is throttled to 3 requests at a time; do not raise that. Output in `data/raw/ltd/`: `TDF_All_Rankings_History_2015plus.csv` and `MANIFEST.txt` (SHA-256, row counts, LeTourDataSet commit). If it stops with "not the one the wrapper was tested with", LeTourDataSet changed internally: run its `make update` instead and pass the resulting `TDF_All_Rankings_History.csv` to step 3.
3. **Validate and convert:** `python src/ingest_letour.py data/raw/ltd/TDF_All_Rankings_History_2015plus.csv` writes `data/raw/extra/letour_<year>.csv` (private) and two small files you can publish: `data/derived/ingest_report.csv` (one row per stage) and `data/derived/identity_suggestions.csv`.
   - A **quarantined** stage (fewer than 100 classified riders, ranks not 1..N, or blank names) is not written: look at the source rows first.
   - A **warning** means unusable times (stage kept, no finish type), a winner that differs from the Wikipedia table, or ranks that disagree with another source.
   - `time_source` says whether times were read as absolute or rebuilt as winner's time + gap. This is the one thing never seen on real data: if many stages show `none`, the `Times`/`Gap` layout differs from what was assumed.
4. **Confirm identities by hand:** `identity_suggestions.csv` lists spellings that might be one rider. Nothing is merged automatically; add `confirmed` or `rejected` rows to `data/raw/identity_aliases.csv`.
5. **Rebuild:** restore the archived pipeline as described in `archive/stage_level_v3/README.md`; the active `src/build_core.py` does not read `data/raw/extra/`.

## What must stay private
`data/raw/ltd/`, `data/raw/extra/`, `archive/stage_level_v3/data/` (all in `.gitignore`). For a public repository build the zip with `python3 -I tools/package_release.py <name>.zip --out release --public`, which leaves out everything `.gitignore` lists. Whether the page itself may embed the full final classification was decided by the owner (D-19).
