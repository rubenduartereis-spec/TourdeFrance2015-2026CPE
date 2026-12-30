# Data sources, licences and constraints

The page shows only what exists for all 12 editions (2015–2026) and for every rider shown (decision D-20). The sources below are the ones the active build reads. Sources that only fed the parked stage-level layer are listed at the end.

| Source | Used for | Terms | In this repository |
|---|---|---|---|
| LeTourDataSet (T. Camminady), run locally by the owner | Final general classification of every finisher (rank, rider, bib number, team, time, gap), stage winners, jersey holders, start and finish towns, planned total distance (a check only) | Code MIT. The data mirror letour.fr, whose terms (ASO) do not allow automated extraction or republication without authorisation | Raw tables `data/raw/ltd/gc_2015_2026.csv` and `stages_2015_2026.csv` are private (git-ignored). Public: top-10 extract `data/derived/edition_gc.csv`, stage extract `edition_stages.csv`, `edition_meta.csv`. The page embeds the full final classification (open decision D-19) |
| Wikipedia, "<year> Tour de France" | Stage dates, stage lengths, terrain class, winners' surnames (cross-check), notes on shortened or stopped stages | CC BY-SA 4.0 © Wikipedia contributors | `data/raw/open/wikipedia_stages.csv`, `stage_notes.csv`, with `SOURCES.md`; attribution and share-alike apply to files derived from them |
| 2025 stage list from the `tour-de-france-2025-dashboard` repository, supplied by the owner | Date, terrain class and length of the 21 stages of 2025 (identical to Wikipedia's table, which a test compares) | Upstream collection not independently established | `data/raw/2025_stages.csv`. Its `published_standings.csv` is an optional independent cross-check in the tests (not stored here) |
| Organisers' stage-type counts, as quoted in Wikipedia's route text (2015, 2017–2019), Cyclingnews and Alltricks (2015 route presentation) | Independent check of the terrain labels; settled seven labels (six conflicts between sources and 2015 stage 4) | CC BY-SA 4.0 (Wikipedia); Cyclingnews and Alltricks quoted for facts only | `data/raw/open/official_stage_counts.csv`, reasons in `data/raw/stage_types_override.csv` |
| `tdf` R package via TidyTuesday (2020-04-07) | Legacy terrain classes of the 2015–17 stages (an older Wikipedia scrape) | Check the package's own repository (not verified here) | `data/raw/tdf_stages_2015_2017.csv`, used as the third source in the terrain precedence (override, then Wikipedia, then legacy) |
| Project hand labels | Terrain of the 2018–19 stages (`stage_types_2018_2019.csv`, marked "verify") and one documented override (`stage_types_override.csv`) | Own work | Committed |
| Award checks (`data/raw/awards_v3.csv`, columns `src_*`) | Podium, jerseys and most combative rider of all 12 editions | Facts, cited per row: letour.fr via LeTourDataSet and Wikipedia; for 2026 also Cycling Weekly, Domestique and ProCyclingUK; combativity also from flobikes (2015–19), Cyclingnews (2021) and Domestique (2026) | Committed |
| Identity aliases (`data/raw/identity_aliases.csv`) | Confirmed and rejected name matches, with a reason each | Own work | Committed |
| Display names (`data/raw/display_names.csv`) | The name the sport uses for 88 riders and 11 surname labels, with the basis of each row | Own work, from the names used by the organisers, teams and the press and by Wikipedia article titles; to be reviewed by the owner | Committed |
| GeoNames, through the open `cities.json` extract (https://github.com/lutangar/cities.json) | Latitude and longitude of 262 of the 322 start and finish towns | CC BY 4.0 © GeoNames (geonames.org) | `data/raw/open/place_coordinates.csv`, rows with source `geonames`. The 17 MB extract is not stored (URL and SHA-256 below); `tools/check_places.py` re-verifies every row against it |
| Wikipedia articles of the places (their coordinates) | 38 places GeoNames lacks: summit finishes, resorts, landmarks | CC BY-SA 4.0 © Wikipedia contributors | same file, source `wikipedia`, article named in `reference` |
| Tourism and local-government pages | 2 places: Foix Prat d'Albis (ariegepyrenees.com), Sarran (cartesfrance.fr, geneawiki) | A position is a fact; pages cited per row | same file, source `web` |
| Project hand placement | 20 places put at a known landmark (about 3 km), each with a GeoNames anchor and a distance limit | Own work | same file, source `hand` |
| Natural Earth, admin-0 countries 1:10 million (naturalearthdata.com), as the GeoJSON of https://github.com/nvkelso/natural-earth-vector | Base map of the route panel | Public domain | `dashboard/geo.js`, a 31 KB reduction made by `tools/build_geo.py`. The source file is not stored (URL and SHA-256 below) |
| D3 v7.9.0 | Charts | ISC | `dashboard/lib/` |
| Barlow and Barlow Condensed (400, 500, 600; 600, 700, 800) | Typefaces, subset to Latin by `tools/subset_fonts.py` | SIL Open Font Licence 1.1, © 2017 The Barlow Project Authors | `dashboard/fonts/` with `OFL-Barlow.txt` |

**Not used:** ProCyclingStats. Its terms forbid robots, scraping and republication, so nothing from it was retrieved or is needed. UCI and ASO regulations are context only.

## What the page takes from each source
- **Classification, team and time gap of every finisher (1,832 rows):** LeTourDataSet. Nothing else is needed for the rider table, the rider level, the field spread, the team views or the career heatmap.
- **Stage table (252 stages):** winner and jersey holders from LeTourDataSet; date, length and terrain from Wikipedia and the 2025 list; towns from LeTourDataSet.
- **Edition measures:** route length is the sum of stage lengths; average speed is the route length over the winner's classification time; starters are teams × riders per team (bib numbers); decisive stage and lead changes come from the yellow-jersey holders. Definitions and checks: `docs/METHODOLOGY.md` §4.
- **Route map (322 towns, 22 countries):** town positions from `place_coordinates.csv` (GeoNames, Wikipedia, two web pages, 20 hand placements; `PC` in `data.js`); base map from Natural Earth (`geo.js`). The positions are checked against the stage lengths (the distance rule, `docs/METHODOLOGY.md` §11) and, for the GeoNames rows, against the open extract (`tools/check_places.py`).
- **Awards (podium, jerseys, combativity):** `awards_v3.csv`, compared in the tests with the classification and the last-stage jersey holders.

## How the 12 editions were verified
Every figure is compared with an independent source in `tests/run_tests.py`: stage winners against the Wikipedia tables (227 individual stages), the final jerseys and the classification top three against the verified awards, route lengths against the Wikipedia infoboxes of 2025 and 2026, route lengths against the planned totals (within 3 %), starters and finishers against the classification and the bib numbers, and 2025 against the independently published standings when that file is present. One podium (2016) had been wrong in an earlier file and was corrected. The full list is in `docs/METHODOLOGY.md` §9.


## Checksums of the map inputs and outputs
| File | SHA-256 |
|---|---|
| `ne_10m_admin_0_countries.geojson`, https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson, retrieved 2026-12-16 | `239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255` |
| `cities.json`, https://raw.githubusercontent.com/lutangar/cities.json/master/cities.json, retrieved 2026-12-16 (172,220 records) | `b5d7880bc94a02842a7a4a77707435e119c5eec2f8073892231093924afbdf7d` |
| `dashboard/geo.js`, built from the first with `python3 -I tools/build_geo.py ne_10m_admin_0_countries.geojson` | `561cc59f4fc58ea7f7e5860b30a47107671986537ae4bb8f49606a7f3f039476` |
| `data/raw/open/place_coordinates.csv` | `ceea1a40d1fc72e90e68df3ba220d3203caefc46db008cdea197e938a47c2e9d` |

The first two are public files on GitHub; anyone can fetch them and check the hash. The last two are in this repository and a test compares them with the hashes written here.

## Licences of this project
- Code: MIT (`LICENSE`).
- Derived data (`data/derived/`, `data/raw/open/`, `data/raw/awards_v3.csv`, `data/raw/identity_aliases.csv`, `data/raw/display_names.csv`): CC BY-SA 4.0, because they derive from Wikipedia content. A non-commercial licence would be incompatible with Wikipedia's share-alike. The town positions also contain GeoNames data (CC BY 4.0), which may be redistributed under CC BY-SA 4.0 with the attribution given here and on the page.
- The final classification embedded in the page follows the decision on publication scope (D-19).

## Parked layer (not read by the active build)
The stage-level layer in `archive/stage_level_v3/` used per-stage rankings of the `tdf` package (2015–2019), the 2025 repository (2025) and LeTourDataSet (2020–2024 and 2026, from the owner's local run), plus ages and nationalities. Those private tables stay in `archive/stage_level_v3/data/` and are git-ignored. See `archive/stage_level_v3/README.md` for when to revive it.

## Third-party notices
**D3** © 2010–2023 Mike Bostock, ISC licence: Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice appear in all copies. THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

**Barlow and Barlow Condensed**: © 2017 The Barlow Project Authors (https://github.com/jpt/barlow), SIL Open Font Licence 1.1, full text in `dashboard/fonts/OFL-Barlow.txt`. The shipped files are subsets of the original fonts (fewer glyphs, no other change); `tools/subset_fonts.py` records the SHA-256 of the originals.

**Wikipedia content**: © Wikipedia contributors, CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Changes: transcribed into tidy tables and recoded (see `data/raw/open/SOURCES.md`).

**GeoNames**: this project contains data from GeoNames (https://www.geonames.org), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), read through the open `cities.json` extract. Changes: 262 positions kept at three decimals in `place_coordinates.csv` and rounded to two decimals (about 1 km) in the page.

**Natural Earth**: made with Natural Earth, free vector and raster map data at naturalearthdata.com, public domain. Changes: clipped to 11° W–21° E and 36.5–58° N, simplified, rounded to 0.01° and delta-coded by `tools/build_geo.py`.

**Brands**: the page is not affiliated with ASO, the Tour de France, Eurosport, DAZN or TNT Sports. Their names appear only in this documentation, to say what inspired the look; no logo, typeface or asset of theirs is used.
