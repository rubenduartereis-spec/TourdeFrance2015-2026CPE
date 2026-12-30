# Cycling Performance Explorer

**How did each Tour de France since 2015 unfold, and how do the riders compare across Tours?**
An interactive D3.js dashboard (coordinated views) on the men's Tour de France, 2015–2026, styled after a television sports broadcast. It describes *observed results*, not physiology: no power or heart-rate data is involved. Not affiliated with ASO, the Tour de France, DAZN, Eurosport or TNT Sports.

**Live page:** https://rubenduartereis-spec.github.io/TourdeFrance2015-2026CPE/ (nothing to install, no sign-in)

![Overview of the dashboard: edition headline, podium and jerseys, final classification](docs/img/overview-1440.png)

Open `dist/cycling-performance-explorer.html` in any modern browser. It is one self-contained file: D3 and the typefaces are inlined, and the page makes no network requests and sets no cookies. With GitHub Pages switched on (branch `main`, root folder), the `index.html` at the root of the repository sends visitors straight to it.

## The rule: only what exists for all 12 editions
Every figure, chart and card is built from data that is present for **every** edition (2015–2026) and **every** rider shown. A category that one edition or one rider lacks is not shown for any of them. That is why the page has no stage-level percentiles (only 2015–2019 and 2025 have them), no ages and no nationalities (not available for all riders), and why each panel renders the same widgets whichever edition is selected. The rule is tested: `tests/smoke_dashboard.py` renders all 12 editions and all 681 riders and compares their structure. Decision record: `docs/DECISIONS.md` D-20; the parked stage-level layer: `archive/stage_level_v3/README.md`.

## What it shows
| Panel | Question it answers |
|---|---|
| Edition tabs and headline | Who won, by what margin, how fast, over how many kilometres, and who started and finished? Ten figures for every edition, plus the Grand Départ; under nine of them a strip of 12 dots and a caption ("fastest of 12") place the Tour among the twelve |
| Podium and jerseys | Who stood on the podium and won the yellow, green, polka-dot, white and most-combative classifications? |
| Final classification | The top ten with their gaps, and the lanterne rouge |
| Field spread | How far behind the winner was every finisher? |
| Stage by stage | For all 21 stages: date, terrain, length, winner and who wore a chosen jersey after the stage; rest days |
| Route map | Where did each stage go? A straight line from its start town to its finish town on a map fitted to the edition, beside the list of the 21 stages (the lines are not the roads) |
| Stage winners | Wins by terrain, by rider and by team project |
| Teams at the start | How many riders each team started and finished with, and its best rank |
| Course design | How the kilometres split into flat, hilly, mountain and time-trial stages in each Tour |
| Course profile, 12 Tours | Where in the race do the mountains, time trials and rest days fall? One row per Tour, one cell per stage, with a dot where a pinned rider won |
| How the Tours compare | Winning margin, average speed, route length, finish rate, lead changes and stage winners, for all 12 editions side by side |
| Field spread, 12 Tours | How spread out was the field in each Tour? A box per Tour (winner to last finisher, middle half, median) on one scale, with pinned riders as dots |
| Who wins where | Who won the most individual stages in the 12 Tours, and on which terrain? One square per win, ranked, ten riders a page; the terrain buttons re-rank |
| Riders | The 681 riders who finished at least one of the 12 Tours: rank per edition, number of Tours, best rank, stage wins and days in each jersey, and a **level** (below) with its 95 % interval |

![The cross-edition panels with two riders pinned: the course profile of the 12 Tours with a dot on every stage the two riders won, and the field spread of each Tour as a box with the riders as dots](docs/img/across-1440.png)

![Route map of the 2022 Tour de France: one line per stage from start town to finish town, coloured by terrain, finish towns numbered, with the list of the 21 stages](docs/img/route-map-1440.png)

The finder at the left of the selection bar lists all 681 riders and the 31 team projects: type a name (case and accents do not matter) or pick from the list. One selection is shared by all panels: click a rider anywhere (podium, classification, stage, heatmap, spread chart, table) to pin him in every view, up to six riders; teams add up. The selection bar shows one chip with a cross per item, a count, Undo, Redo, Copy link and Clear all (which returns the filters, sort and jersey to their defaults as well; the edition stays), and each panel has its own Reset. The filters of the Riders panel (minimum Tours finished, finished the latest Tour, jersey) and the terrain legend narrow what is shown, and the Riders list can be sorted by Level, best rank, Tours finished, name or the rank in any one edition. Team *projects* follow one licence across sponsor renames (for example Sky → Ineos Grenadiers).

![Two riders pinned from the finder: chips with a cross in the selection bar, both riders highlighted in the podium and the classification, with Undo, Redo, Copy link and Clear all beside them](docs/img/selection-1440.png)

## Interactions, keys and sharing
- **Keyboard.** Tab and Enter or Space operate every control; the arrow keys, Home and End move along the edition tabs; Esc closes a tooltip and then clears the selection; Ctrl/Cmd+Z undoes and Ctrl+Shift+Z (or Ctrl+Y) redoes, while in the finder box Ctrl+Z edits the text you are typing.
- **Touch.** A tap opens the tooltip of a mark; on the field-spread chart a tap or a drag along the chart reads the finisher under the finger.
- **Share.** The address holds the view (edition, pinned riders and teams, filters, sort). The chain button copies it, and four example views are linked in the help ("How to read this"). A link works for other people once the page is hosted, for example on GitHub Pages; on a local file it only works on the same computer.
- **No downloads.** The page is read-only on purpose (D-68): every finisher of an edition is a table under the classification, and *Copy link* shares the exact view.
- **Pages of ten.** The final classification and the Riders list show ten rows at a time (first, previous, next, last), so a panel keeps its size and the page never grows (D-58). Panels carry one short line; definitions sit one click away in the "i" notes (D-59). The field-spread chart can be read with the keyboard (D-60) and the layout reflows down to 320 px (D-61).
- **What is offered and what is left out, with sources:** `docs/INTERACTIONS.md` (54 expected interactions audited; natural-language questions, brushing, pan and zoom, saved notes and print are deliberately not provided).

## Run, rebuild, test
```
pip install -r requirements.txt
python tests/run_tests.py                  # data, uniformity, privacy, security, level-model, import-kit and packaging checks (no network)
python src/make_standalone.py              # writes dist/cycling-performance-explorer.html
python tests/smoke_dashboard.py [shots]    # browser checks (needs Playwright with Chromium and Pillow; optional)
python tools/level_model_check.py          # out-of-sample comparison of the level model with its alternatives
python tools/make_screenshots.py           # regenerates docs/img/*.png from the built page
python src/build_core.py                   # rebuilds dashboard/data.js; needs the private tables in data/raw/ltd/
python tools/check_places.py cities.json   # re-verifies the town coordinates against the open GeoNames extract (URL and SHA-256 in docs/DATA_SOURCES.md)
python tools/build_geo.py ne_10m_admin_0_countries.geojson   # rebuilds dashboard/geo.js, the base map, from Natural Earth (URL and SHA-256 in docs/DATA_SOURCES.md)
python tools/subset_fonts.py               # rebuilds the self-hosted fonts from the original OFL files (needs fonttools)
```
A public clone has no private raw tables: it can run the tests and `make_standalone.py`, not `build_core.py`. The two checks that need those tables, or the 2025 repository zip, are skipped rather than failed, and say so.

## Method in brief
- **Level** of a rider: for each Tour he finished, **p = 1 − (rank − 1)/(N − 1)**, the share of the other finishers he beat in the final classification. His level is the mean of his p values shrunk towards the field mean by an empirical-Bayes factor, so a rider seen once is not ranked above one seen eight times on luck; the interval is ±1.96 posterior standard deviations. It measures where a rider *finishes*, not how strong he is: a sprinter or a domestique working for a leader scores low by design.
- **Route length** is the sum of the 21 stage lengths (the distance actually raced, which differs from the planned total in 2025 and 2026); **average speed** is route length divided by the winner's classification time.
- **Starters** are counted from the bib blocks (one block of ten numbers per team); **led for good from** is the first stage after which the eventual winner never lost the yellow jersey; **lead changes** count changes of yellow-jersey holder between consecutive stages.
- **Route map**: each stage is a straight line between its start and finish towns on a Lambert conformal conic map fitted to the edition; the positions (GeoNames, Wikipedia, 20 hand-placed landmarks) are checked by a *distance rule*: on all 252 stages the line is never longer than the stage itself.
Full definitions, formulas and checks: `docs/METHODOLOGY.md`; every decision with its justification: `docs/DECISIONS.md`; why each chart looks the way it does, with a heuristic review of the page against published heuristics: `docs/DESIGN.md`; which interactions viewers expect, where that comes from and how the page fares: `docs/INTERACTIONS.md`.

## Limitations (the short list)
1. **Finishing rank is not strength.** Riders who work for a leader, and riders who abandon, are under-represented or score low; the level compares finishing positions among finishers only.
2. Editions are pooled although routes, fields and rules differ; the level is relative to each field.
3. Names and team strings follow letour.fr as mirrored by LeTourDataSet (some accents are missing, D-33); team *projects* are our grouping. No rider-type labels are given, because the data do not support a fair one (D-32).
4. Terrain classes follow Wikipedia's stage tables; seven labels (six disputed between sources, and 2015 stage 4) were settled against the organisers' own counts of stage types, which the table now reproduces for 2015, 2017, 2018 and 2019 (`docs/METHODOLOGY.md` §6). The 2015 stage 4 label is inferred from two organiser counts, not read from the organisers' stage-by-stage pictograms. Stage lengths in the source are rounded to 0.5 or 1 km in 2020, 2022 and 2023, so those route lengths can differ from Wikipedia's infobox by up to 3.6 km.
5. 2019 stage 19 was stopped (no winner); 2026 stages 9 and 21 were shortened and 2026 stage 21 was neutralised: each is annotated in the page.
6. **The map is not a route.** Lines join two towns as the crow flies: ten stages are many times longer than their line (mountain loops, Paris circuits) and the transfers between stages are not drawn. Positions are rounded to about 1 km, and 20 of the 322 towns are placed by hand to about 3 km (`docs/METHODOLOGY.md` §11).

## Data, licences, privacy
Sources, terms and third-party notices: `docs/DATA_SOURCES.md`. Security and privacy: `docs/SECURITY.md`. Code is MIT; derived data are CC BY-SA 4.0. Town positions: GeoNames (CC BY 4.0) and Wikipedia (CC BY-SA 4.0); base map: Natural Earth (public domain). Raw third-party tables never leave the owner's machine (`.gitignore`); the page contains no birth dates, ages or nationalities.

## Repository layout
```
dashboard/     index.html (source), data.js (generated, 98 KB), geo.js (generated base map, 31 KB), lib/ (D3 7.9.0), fonts/ (Barlow and Barlow Condensed, SIL OFL)
dist/          cycling-performance-explorer.html (generated; CSP with script hashes)
src/           build_core.py (data), stage_types.py, stage_calendar.py, tdfkeys.py, tdfnames.py, make_standalone.py, ingest_letour.py (optional kit)
tools/         package_release.py, subset_fonts.py, level_model_check.py, finder_stats.py, make_screenshots.py, build_geo.py, check_places.py, ltd_fetch_since_2015.py (optional local fetch)
data/raw/      awards_v3.csv, identity_aliases.csv, stage_types_override.csv, 2025_stages.csv, open/ (Wikipedia layer, stage notes, place_coordinates.csv); ltd/ is private
data/derived/  small attributed extracts: edition stages, top-ten classifications, edition metadata, stage lengths, calendar, terrain classes
docs/          DECISIONS, DESIGN, INTERACTIONS, METHODOLOGY, DATA_SOURCES, SECURITY, LOCAL_DATA_RUN, img/ (README screenshots), research/
tests/         run_tests.py, smoke_dashboard.py
archive/       stage_level_v3/ (parked layer, README inside)
```

## Author and credits
Built by Rúben Duarte Reis (rubenduartereis@gmail.com) as a personal portfolio project, with the assistance of Claude (Anthropic). The decisions are the author's and are recorded, with their reasons, in `docs/DECISIONS.md`. Code under the MIT licence (`LICENSE`).

D3 v7 (ISC); Barlow and Barlow Condensed (SIL OFL, The Barlow Project Authors); Wikipedia (CC BY-SA 4.0); GeoNames (CC BY 4.0); Natural Earth (public domain); LeTourDataSet (MIT code, letour.fr data). Ideas: the habit, from *Tour de Data*, of stating confounders next to every comparison, and the broadcast graphics of cycling television as a visual reference only (no logos, typefaces or assets are used).
