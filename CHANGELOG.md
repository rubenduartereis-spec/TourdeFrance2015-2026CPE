# Changelog

## v11c, checkpoint 13 (2026-12-30)
- **Most combative (D-72):** the swatch of the award is now a red race number (an outline with four pins and a number) instead of a page icon that read as a document. The four jersey swatches are unchanged.
- **Screenshots:** the images in `docs/img/` are saved in full colour again. A 160-colour palette, chosen to save space, had merged the small green and red areas (green jersey, polka dots, most-combative swatch) into the dark blues, so the images showed dull teal and khaki instead of the page's green and red. `tools/make_screenshots.py` no longer quantises.
- **Tests:** 98 data checks and 230 browser checks (one new: the swatch is a race number at 27 px in a 38 px square).

## v11b, checkpoint 12 (2026-12-30)
- **Repository:** the README links the live page, `https://rubenduartereis-spec.github.io/TourdeFrance2015-2026CPE/`, the GitHub Pages address of the repository. The dashboard is unchanged: the built page is byte-identical to v11.

## v11, checkpoint 11 (2026-12-29)
- **Read only (D-68):** the two CSV buttons (final classification, Riders list) and the code that built the files were removed. The table of every finisher and *Copy link* remain. A test checks that no control, no code and no click in a whole run offers or triggers a download.
- **Clear all (D-70):** returns riders, teams, terrain focus, jersey, minimum Tours, "finished the latest Tour", sort, the page of the Riders list and the finder text to their defaults; the edition stays. It is enabled whenever anything differs (the status line counts view settings), Esc does the same, and Undo brings everything back.
- **Finder (D-69):** one box for riders and teams is kept; the split into two was measured and not adopted (`tools/finder_stats.py`, test "finder (D-69)": 99 letters saved over 681 riders, none for the 31 teams, about 230 px taken from the sticky bar).
- **Public files cleaned (D-71):** README, CHANGELOG, DESIGN, DECISIONS, INTERACTIONS, tests and code comments cite only external literature, data sources and decisions. The justifications of the decisions that rested on other material were rewritten with published sources; `docs/DESIGN.md` gains section 9 (interaction idioms), section 10 (chart choices and alternatives) and section 11 (references). Working notes and the state file are private and git-ignored, and `tools/package_release.py --public` and the data tests refuse a build when a term of the private list occurs in a published file.
- **Repository:** social preview image `docs/img/social-preview-1280x640.png`; the README states that the work was done with the assistance of Claude.
- **Tests:** 98 data, privacy, security, level-model and packaging checks and 229 browser checks (the three CSV checks became one read-only check; new: Clear all from a fully changed state, a changed sort alone, Esc with settings changed).
- **Docs:** D-68 to D-71, INTERACTIONS (D6 export now not provided; tally 11 added, 12 not provided), SECURITY (read only), README, DESIGN.

## v10, checkpoint 10 (2026-12-27)
- **Headline figures in context (D-62):** under nine of the ten figures a strip of 12 dots (one per Tour, the Tour shown in yellow) and a caption in words ("fastest of 12", "joint 3rd most of 12", "same in 8 other Tours").
- **Field spread, 12 Tours (D-63):** a box per Tour on one scale (winner to last finisher, middle half, median) with pinned riders as dots.
- **Who wins where (D-64):** the 105 riders with an individual stage win, one square per win coloured by terrain, ranked, ten a page; the terrain buttons re-rank; pinned riders first.
- **Course profile, 12 Tours (D-66):** 12 rows of 21 cells by terrain with the rest days as gaps; a ringed dot marks every stage won by a pinned rider.
- **Bar scale stated (D-65):** the final classification says "Gap to the winner, full width +12′34″" above the rows.
- **Text cap (D-67):** 18 words a line as before, 90 words in all (79 now).
- **Docs:** D-62 to D-67, DESIGN rows F-13 to F-18, section 10 and the limits, README.
- **Tests:** 97 data, privacy, security, level-model and packaging checks and 229 browser checks (23 new: strips and captions in all 12 editions, boxes against recomputed quartiles, the whole wins list over 11 pages, the course profile).

## v9, checkpoint 9 (2026-12-26)
- **Pages of ten (D-58):** the final classification and the Riders list show ten rows at a time with first, previous, next and last buttons and a label such as "Positions 11–20 of 150", so the panels never change size when the viewer asks for more. Pinned riders stay above every page of the Riders list; the selected riders are listed under the classification pager with their own rank. Measured at 1440 px: the page is 6,471 px tall instead of 7,547 and the Riders panel 1,345 px instead of 2,264; all 15 classification pages of 2023 and all 69 Riders pages have identical panel, pager and page heights at 1440, 390 and 320 px.
- **Self-explanatory panels (D-59):** the explanatory sentences were cut from about 385 words to 58 (a test caps each line at 18 words and the total at 70). What a viewer needs to trust a number moved into three "i" notes (classification, field spread, riders), opened on demand, closed with Esc without losing the selection; the form carries the rest (axis titles, keys, direct labels). The caption that the map draws straight lines stays visible, because it prevents a misreading.
- **Keyboard route for the field-spread chart (D-60):** one tab stop; left and right arrows move one finisher, Shift or Page Up and Down ten, Home and End jump, Enter pins, Esc closes; every move is announced.
- **Reflow at 320 px (D-61):** no sideways scrolling, and the smooth scroll to the top of the example links no longer gets lost.
- **Docs:** D-58 to D-61, `docs/INTERACTIONS.md` (54 expectations: 30 met, 12 added, 1 partial, 11 not provided), DESIGN rows H7, H8, H10, F-1 and the limits.
- **Tests:** 95 data, privacy, security, level-model and packaging checks and 206 browser checks (25 new: pages, stable sizes, keyboard route, notes, text budget, 320 px).

## v8, checkpoint 8 (2026-12-24)
- **Expected interactions (D-51):** `docs/INTERACTIONS.md` lists 53 things a viewer of a dashboard can expect, in seven groups, from sources dated 2007 to 2026 (Bach et al. 2022, Dimara and Perin 2020, Molina León et al. 2026, Liang et al. 2026, Snyder et al. 2024, WCAG 2.2, Chartability, Data Navigator, UXPin, Observable, Alfy and others, with links), and audits the page against them: 30 met, 10 added in this release, 2 partly met, 11 not provided with a reason each.
- **Added by the audit:** the view lives in the address and a Copy link button shares it, with four example views in the help (D-52); "Sort by" in the Riders panel with 16 orders (D-53); Redo (D-54); a table of every finisher under the classification, a row for pinned riders ranked below tenth, and CSV export of the classification and of the Riders list (D-55); inspection of the field-spread chart by touch, pinned labels that no longer overlap, and initials when two riders share a surname (D-56); a coverage line in the footer and the list of what is deliberately not provided (D-57).
- **Finder and selection (2026-12-21, D-43 to D-47):** riders appear under the name the sport uses (88 curated display names in `data/raw/display_names.csv`, such as Pello Bilbao; the registered name stays searchable); the default minimum is one Tour (411 of 681 riders were hidden by the old default of three); a finder with a scrollable list of 681 riders and 31 team projects; multi-selection with chips and crosses (up to six riders, teams add up); the panels are grouped into those that show one edition and those that compare all twelve.
- **Selection bar and chart refinements (D-48 to D-50):** selection-bar behaviour, focus never hidden behind sticky bars, charts redraw when the width changes, median and last-finisher markers, terrain focus on the baseline; the ideas not adopted are in `docs/DESIGN.md` §9.
- **Defects fixed (found by the new tests):** an address such as `?s=__proto__` crashed the Riders list; the example links were 17 px high; on a touch screen the browser's follow-up mouse events hid the tooltip and pinned a rider (synthetic events had passed); Ctrl+Z did nothing right after a pick in the finder; pinned labels overlapped and "YATES" was ambiguous.
- **Docs:** `docs/INTERACTIONS.md` (new), `docs/DESIGN.md` (H2, H3, H10, F-9 to F-12, limits, §9), D-43 to D-57, README (interactions, keys, sharing).
- **Tests:** 95 data, privacy, security, level-model and packaging checks (7 new: display names, privacy of contact data) and 181 browser checks (82 new: finder, selection bar, groups, address state, sort, Redo, table, CSV, touch, labels, coverage).

## v7, checkpoint 7 (2026-12-20)
- **Route map (D-40, D-41, D-42):** a new panel after "Stage by stage" shows where each stage went. One straight line per stage from its start town to its finish town, coloured by terrain, a disc numbered by stage at the finish, a dashed ring for the 16 stages that start and finish in one town, and the list of the 21 stages beside the map (below it on phones). The map is fitted to each edition (Lambert conformal conic; scale within 0.7 % across the towns of a map) with a scale bar, five mountain ranges and reference towns named. Hover or focus on a row, disc, line or stage card highlights the same stage in all three places and draws the route with both town names; a click pins the winner like everywhere else; the terrain buttons focus a terrain on the map, the list and the strip. The panel states that the lines are not the roads.
- **Town coordinates (D-41):** `data/raw/open/place_coordinates.csv` gives a position for each of the 322 places (262 GeoNames records, 38 from Wikipedia articles, 2 from tourism pages, 20 placed by hand), each row with its source and, outside GeoNames, an anchor and a distance limit. A test applies the distance rule to all 252 stages (the line is never longer than the stage, +3 km): 0 violations. `tools/check_places.py` re-verifies the GeoNames rows against the open extract.
- **Base map (D-42):** Natural Earth countries clipped, simplified and delta-coded into `dashboard/geo.js` (31 KB, 22 countries) by `tools/build_geo.py`; drawn by D3 without any request, no tiles. Attribution to GeoNames, Wikipedia and Natural Earth on the page and in `docs/DATA_SOURCES.md`, with SHA-256 of the inputs and outputs.
- **Defect fixed (found by the new tests):** on a phone the Teams panel was 2 px wider than the screen in the editions with nine-rider teams (2015, 2016); the blocks now sit under the team name on phones, and the browser test loads all 12 editions at 390 px. A second one: after pinning a winner from the keyboard the stage highlight and tooltip vanished, because the browser sends a stray `mouseover` when a redraw replaces the element under a resting pointer; a keyboard-focused element now keeps its highlight and tooltip until focus moves (a mouse click does not count as keyboard focus).
- **Data:** `data.js` gains `PC` (one [latitude, longitude] per place, rounded to 0.01°); every other key is unchanged (verified).
- **Docs:** `docs/DESIGN.md` §7 (route map), `docs/METHODOLOGY.md` §11, D-40 to D-42, `data/raw/open/SOURCES.md`, README (screenshot, limitation 6).
- **Tests:** 88 data, privacy, security, level-model and packaging checks (15 new: coordinates, the distance rule, the base map, the recorded checksums, the Pages entry point) and 99 browser checks (25 new on the map, the keyboard path and the all-editions phone check).
- **New tools:** `tools/build_geo.py`, `tools/check_places.py`.
- **GitHub Pages:** a root `index.html` redirects to `dist/cycling-performance-explorer.html` (no script, its own CSP).

## v6, checkpoint 6 (2026-12-16)
- **2015 flat stage (D-07):** the organisers' count needs a seventh flat stage in 2015. Wikipedia's route text, Cyclingnews' route presentation (nine flat stages) and Alltricks' key figures (9 flat, 3 hilly, 7 mountain) leave stage 4 (Seraing-Cambrai, cobbles) as the only candidate, so it is now flat and 2015 reproduces the count 7/5/7 exactly (all four editions with a count are reproduced). Inferred from the counts: the organisers' stage-by-stage page could not be opened from here (link in `docs/METHODOLOGY.md` §6).
- **Heatmap gradient (D-35):** the five classes still gave 1st and 3rd one colour; the heatmap now uses a continuous reversed-viridis ramp on a log scale of the finishing position with a gradient key (1st against 3rd: ΔE*ab 51, was 2.0 with the ramp of v4 and 0 with the classes of v5). Tests: one fill per rank in every edition, lightness order, podium differences, colour-vision simulation, contrast, gradient ends and ticks, no overlapping tick labels at 390, 768 and 1440 px.
- **Heuristic review (`docs/DESIGN.md`, D-36 to D-39):** the page was checked against the ten information-visualisation heuristics of Forsell and Johansson (2010) and a seven-question ethics checklist. Fixed: the winner's bar in the top-ten list no longer has the same length as the tenth rider's (it is a marker at zero, D-38); the six small multiples label their smallest and largest value (D-38); avatars are neutral and holder bands no longer reuse terrain hues, while each charted rider has one colour in the line, card, avatar, chip and every outline (D-37); each rider card draws the 95 % interval of the level (D-39); Level is defined beside the heatmap and on hover; a "How to read this" button sits in the always-visible selection bar (D-39). Decided against rider photos and team logos (D-36).
- **Defect fixed:** the tooltips of the D3 charts (small multiples, field spread, course bars, level lines) printed their markup as text; a browser test now hovers every kind of target.

## v5, checkpoint 5 (2026-12-15)
- **Owner answers applied (2026-12-14):** licence holder and security contact Rúben Duarte Reis (name and e-mail; the phone number is in no public file); D-19 closed, the full final classification stays embedded; copyright line in the page footer.
- **Terrain verified against the most reliable source (D-07):** the organisers' counts of flat, hilly and mountain stages, quoted in Wikipedia's route text for 2015, 2017, 2018 and 2019 (`data/raw/open/official_stage_counts.csv`), decide six disputed labels; the counts are reproduced in 2017–2019, and one 2015 flat stage stayed unidentified (settled in v6). Label statuses are now `agreed`, `wikipedia only`, `legacy only`, `checked` and `override`; none is left `disputed`.
- **Route lengths:** the infobox totals of all 12 editions are compared (`data/raw/open/infobox_distance.csv`): eight within 0.1 km, the others within 3.6 km because Wikipedia prints stage lengths rounded in 2020, 2022 and 2023 (kept as the best open per-stage source; stated in the page).
- **Graphics (D-30, replaced in v6 by D-35; D-31):** the classification heatmap used five rank classes with a colour key instead of a continuous ramp that could not separate the top ten; the win tallies no longer cut equal totals arbitrarily (a summary line says how many share the total); the Team time trial label and the rider-card figures no longer wrap; the jersey band says what its colours mean; the "How to read this" notes gain names, level range and rider-type statements.
- **Evaluated and left unchanged:** a normal-scores (probit) level model against the percentile model, out of sample (D-34); rider-type labels (D-32); restoring accents (D-33).
- **README:** four screenshots in `docs/img/` (`tools/make_screenshots.py`).
- **Tests:** 73 data, privacy, security, level-model and packaging checks (one compares the 2025 jerseys with an external zip and is skipped when it is absent) and 55 browser checks. New: all 12 infobox totals, organisers' terrain counts, display-name repeats and brand spellings, level-model comparison, rider-type evidence, heatmap classes (fills, lightness order, contrast, key), win tallies recounted independently in all 12 editions, page notes quoting figures computed from the data. Test counts are quoted here only.
- **New tools:** `tools/level_model_check.py`, `tools/make_screenshots.py`.

## v4, checkpoint 4 (2026-12-13)
- **Uniform-data rule (D-20):** the page now shows only categories that exist for all 12 editions and every rider shown. Rebuilt around the final classification of all 1,832 finishers, the 252-stage table and the verified awards; per-stage percentiles, ages, nationalities, finish types and the weeks view are parked in `archive/stage_level_v3/` (D-21).
- **Panels** (the same for every edition): edition view with podium, jersey cards, jersey ribbon, classification top ten, field spread, winning margins and stage strip; rider table and cards for the 681 riders who finished (level with 95 % interval, wins by terrain, jerseys); career heatmap; team views; course design by terrain and kilometres; winners by terrain; six edition trends.
- **New measures:** route length = sum of stage lengths, average speed, starters, decisive stage and lead changes (D-22), each cross-checked (starters and finishers, lead changes, planned totals within 3 %, Wikipedia infobox totals of all 12 editions).
- **Identity:** symmetric matching rule, audit of near-duplicates and anagrams, two aliases found by it (Atapuma John/Jhon, Mc Lay/McLay), display-name artefact "Tobias Lund Lund Andresen" collapsed (D-23).
- **Look:** broadcast-style identity inspired by cycling coverage on Eurosport, DAZN and TNT Sports, with no logos or proprietary typefaces (D-24); Barlow and Barlow Condensed subset to about 21 KB per file by `tools/subset_fonts.py` (D-25).
- **Accessibility** tested in a browser at 390, 768 and 1440 px (D-26): contrast measured on real pixels, 24 px targets, focus kept after redraws. Defects found and fixed: duplicate element id, lost keyboard focus after pinning, jersey bands under 24 px, an overlapping total on narrow screens.
- **Pipeline:** `src/build_core.py` (+ `stage_calendar.py`) replaces `build_v3.py`; the build is byte-reproducible and tested.
- **Tests:** 67 data, privacy, security and packaging checks and 52 browser checks (`tests/run_tests.py`, `tests/smoke_dashboard.py`).
- **Docs rewritten:** README, METHODOLOGY (new), DECISIONS (D-20 to D-29, statuses of D-01 to D-19), DATA_SOURCES, SECURITY, LOCAL_DATA_RUN, `data/raw/open/SOURCES.md`.

## v3, checkpoints 1–3 (2026-12-09 and 2026-12-10; stage-level layer, now parked)
- **Edition view** for all 12 editions: podium, jersey cards and per-stage jersey ribbon, GC top ten with gaps, winning margins, stage strip (terrain, winner, finish type, real rest days).
- Source-layered pipeline (`src/build_v3.py`); small attributed extracts in `data/derived/`; awards verified for 2015–2026.
- Terrain labels with provenance and six flagged stages; sensitivity analysis.
- Weeks defined by real rest days; reliability of fade/build stated.
- Dashboard: broadcast-style design, selection bar (chips, Undo, Clear all), per-panel clear buttons, mobile filter toggle, width-adaptive charts, dark mode.
- Import kit for 2020–2024 and 2026 (`tools/ltd_fetch_since_2015.py`, `src/ingest_letour.py`), verified on synthetic data only.
- 33 data, privacy, security and packaging tests; 18 browser checks; packaging modes `checkpoint` and `--public`.
- Stage strip: team time trial tiles show the winning team (BMC, Jumbo, Visma) instead of "Team"; the in-page note points to `docs/LOCAL_DATA_RUN.md`.
- Fixed: edition metadata counted 24 stages for 2022 (LeTourDataSet counts transfer rows); now 21.
- All documentation and comments in British English (research notes translated; the validation outputs keep their original Portuguese file and column names, with a glossary in `docs/validation/README.md`).

## v2
Stage number, age at the Tour and team project on every row; awards (jerseys, combativity, podium); finish types where stage times exist; identity keys no longer lose ø and ł.

## v1
First coordinated-views dashboard on 2015–2019 and 2025: landscape, fingerprint, career, riders in focus.
