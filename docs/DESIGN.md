# Design rationale and heuristic review

Why each panel looks the way it does, how the page was checked against published heuristics, and what the check found and changed. Decision IDs (D-xx) refer to `docs/DECISIONS.md`; the browser tests that guard each fix are in `tests/smoke_dashboard.py`.

**Where the heuristics come from.** The ten information-visualisation heuristics of Forsell and Johansson (2010), numbered H1 to H10 here: H1 information coding, H2 minimal actions, H3 flexibility, H4 orientation and help, H5 spatial organisation, H6 consistency, H7 recognition rather than recall, H8 prompting, H9 remove the extraneous, H10 dataset reduction. They are read together with Nielsen's ten usability heuristics (Nielsen Norman Group, updated 2024), Shneiderman's information-seeking mantra (1996), the task typology of Brehmer and Munzner (2013), the ranking of visual channels by accuracy (Cleveland and McGill, 1984; Munzner, 2014), WCAG 2.2 and the Chartability audit points. Full references are in section 11.

## 1. Users, data and tasks

**Users.** A cycling fan or analyst who wants to understand one Tour de France (who won, by how much, on what kind of course) and to place a rider in the 2015–2026 record.

**What (data abstraction).** 12 editions; 1,832 classified finishes of 681 riders (ordinal rank, quantitative gap in seconds); 252 stages with a terrain class (nominal: flat, hilly, mountain, individual and team time trial), length (ratio), date and winner; jersey holders after each stage; 112 team strings in 31 team projects. Only categories that exist for every edition and every rider are used (D-20), so every panel can be read the same way for any year and any rider.

**Why (task abstraction).** The verbs in brackets are those of Brehmer and Munzner (2013).

| Task | Targets | Panels |
|---|---|---|
| Summarise one Tour (consume, identify) | Winner, margin, speed, field size | Hero, podium |
| Compare the top finishers (compare) | Gaps in time | Final classification |
| Summarise a distribution (summarise) | Spread of the whole field | Field spread |
| Browse and locate stages (browse, lookup) | Terrain, length, winner, jersey holder per stage | Stage by stage, Stage winners |
| Compare editions (compare trends) | Terrain mix, winning margin, speed, field | Course design, How the Tours compare |
| Look up a rider and follow him across editions (lookup, compare) | Rank per edition, level, wins and jersey days | Riders |

## 2. How: the idioms and why they were chosen

| Panel | Marks and channels | Why this idiom |
|---|---|---|
| Edition tabs, hero | Text and icons; position = time order; winner abbreviation on each tab | Overview first: the twelve winners are visible at once, and the ten figures people ask about most sit on one screen. Large numerals are read without searching. Decoration (outline year, corner marks) is confined to this block. Under nine of the ten figures a strip of 12 dots and a caption in words place the Tour among the twelve (D-62). |
| Podium and jerseys | Position for the order (2-1-3), jersey colour plus jersey icon plus name | A familiar metaphor; the step heights are fixed and carry order only, the times are printed. |
| Final classification | Sorted list; bar **length** = time behind the winner on one scale, the winner at zero (D-38) | Length on a common scale is the most accurate quantitative channel; sorting by value makes lookup trivial; the value is printed beside each bar. |
| Field spread | Line and area: x position = finishing position, y position = time behind | Every finisher has one x position, so the whole distribution is visible without binning; the top-ten band gives the scale of the "front". |
| Stage by stage | Small multiples: one card per stage with the same encoding; terrain = stripe + icon + label; jersey holder = bottom band | A repeated card is read as a sequence; terrain is told three ways so it survives colour-vision deficiency and black-and-white printing; rest days are drawn, not skipped. |
| Route map | Position on a conformal map: one straight line per stage from its start town to its finish town in the terrain colour; a disc numbered by stage at the finish; the 21 stages listed beside it (D-40) | The strip says how long, how hard and who won; only a map says where. Position is the strongest channel for place. The list is the exact record and the keyboard route; the map is the overview. The lines are not roads and the panel says so. |
| Stage winners | Sorted bars on a zero baseline, chips for the actual stages | Counts are compared by length; the chips keep the link to the stage numbers. |
| Teams at the start | One block per rider (filled = finished, empty = left the race) | A unit chart: with at most nine riders per team, counting blocks is exact and shows the loss at a glance. |
| Course design | Stacked bars of kilometres by terrain, 12 editions | The total and the flat share (on the common baseline) compare well; other segments are read from tooltips and the terrain toggles. This is the known weakness of any stacked bar. |
| Course profile, 12 Tours | Small multiples: 12 rows of 21 cells, hue = terrain, a gap after each rest day, a dot with a white ring where a pinned rider won (D-66) | Order and position, which stacked kilometres lose; one stage axis for all rows; the ring is needed because rider hues and terrain hues coincide. |
| How the Tours compare | Six sparklines, each on its own scale, selected edition marked, smallest and largest value labelled (D-38) | The measures have different units, so a shared axis would be meaningless; the labels give the scale that axes would. |
| Field spread, 12 Tours | Boxplot per Tour on one scale: bar = winner to last finisher, box = middle half, white line = median; pinned riders as dots (D-63) | The distribution of the field, comparable twelve times; range whiskers because the right tail of the field is long and the last finisher is a quoted figure. |
| Who wins where | Unit squares, one per individual stage win, hue = terrain, one square size on every page, ranked, ten riders a page (D-64) | Counting aligned squares from one baseline is accurate; the total is printed; terrain buttons re-rank. |
| Riders: level lines | Position on a common scale (share of finishers beaten), one line per charted rider, names written at the line ends | Direct labels instead of a legend; gaps are left as gaps (not classified). |
| Riders: heatmap | Fill = finishing position on a logarithmic scale (reversed viridis), the rank printed in every cell, blank cell = not classified (D-35) | Rows are riders, columns editions, so a career reads left to right; the log scale gives ranks 1, 2 and 3 clearly different colours while 100th and 150th stay close, which matches how rank differences are judged. |
| Riders: cards | Figures, a 95 % interval bar (D-39), counters with terrain and jersey icons | The card is the "details on demand" step of the mantra. |

Narrative structure (storytelling lecture): a **drill-down story** with a short author-led start. The hero is the author's one-screen story of an edition; the panels below let the reader explore freely, and the edition tabs are the entry point of every drill-down.

## 3. Colour system

One hue has one meaning in one view. Where two sets of hues are needed, they are never used as fills of the same kind of mark (D-37).

| Role | Encoding | Rule |
|---|---|---|
| Terrain (5 classes) | Hue plus icon plus label | Never colour alone. Green flat, amber hilly, red mountain, blue time trial, purple team time trial. |
| Jerseys (4 plus combativity) | The jersey's own colour plus a jersey icon plus the rider's name | Used only where a jersey is meant. |
| Finishing position (ordinal, up to 174 levels) | Reversed viridis on a log scale | Perceptually ordered, lightness never rises with a worse position (so it also reads in black and white), the number is printed in every cell (D-35). |
| Rider identity (nominal, at most six charted riders) | One colour per charted rider, assigned in pin order; the three highest-level riders when nothing is pinned | Appears as a line, a chip, a card border, an outline, an avatar, never as a fill beside the terrain colours, and always with the name written next to it. Same colour for the same rider in every panel (D-37). |
| Everything else | Dark navy panels, slate grey, one yellow accent for the edition and the selection | Yellow means "this edition", "selected" or "winner". |

Text contrast is at least 4.5:1 everywhere, measured on the rendered pixels (including text over gradients). The heatmap's three podium colours stay apart under simulated protanopia, deuteranopia and tritanopia (see the tests).

## 4. Heuristic evaluation

**Method.** One evaluator (the author, assisted by Claude) went through the whole page at 1440 px in two states, nothing pinned and three riders pinned, then checked 768 and 390 px with the automated layout tests. Heuristic evaluation is normally done by several evaluators working separately (Nielsen, 1994); this is a limitation, and no user test was run.

| Heuristic | Verdict | Evidence and findings |
|---|---|---|
| H1 Information coding | Good after fixes | Quantities use position or length, categories use hue with redundant icon and label. Fixed: F-1 (one quantity per bar length), F-4 (uncertainty only as text), F-5 (sparklines without a scale). |
| H2 Minimal actions | Good | A rider can be pinned from nine places (podium, jersey card, classification row, stage card, jersey band, most-wins bar, heatmap row, line, card); one click changes edition from the tabs or from either cross-edition chart; Undo, Redo, Clear all and per-panel Reset; the address and a Copy link button keep a view (D-52, D-54). |
| H3 Flexibility | Good after fixes | Four filters, up to six pinned riders, terrain focus, four jerseys, everything operable by keyboard. "Sort by" offers 16 orders (Level, best rank, Tours finished, name, the rank in any one edition) in a select rather than in clickable headers (D-53); a view can be shared by link (D-52); the lists are deliberately not offered as downloads (D-68). Earlier versions left sorting out to keep the page small; the audit of expected interactions (D-51) showed it was expected. |
| H4 Orientation and help | Fixed | Scope tags say "edition" or "all 12 editions" on every panel and the selection bar says what is pinned. F-6: the help text was at the foot of a 6,000 px page; a "How to read this" button now sits in the sticky selection bar. |
| H5 Spatial organisation | Good | Single-edition panels first, then cross-edition panels, then the riders (which need the filters); related panels share a row on wide screens and stack below 900 px. Rows of the heatmap get uneven when a long name wraps; full names were kept over tidy rows. |
| H6 Consistency | Fixed | F-2: the same rider had different colours in different panels (a hash colour on the avatar, another on the line) and holder bands reused terrain hues. F-3: the defaults showed the card of a rider in a colour that differed from his line. |
| H7 Recognition rather than recall | Fixed | Direct labels on lines, terrain legend doubles as the filter, jersey and terrain icons repeat everywhere. F-6: Level is defined in the "i" note of the Riders panel and on hover or focus, and the line chart's axis is titled "Finishers beaten". |
| H8 Prompting | Good | Panels carry at most one short line and the form carries the meaning (labels, keys, axis titles; D-59); the selection bar prompts when empty; Reset buttons appear only when there is something to reset; hover highlights the same rider in every panel. |
| H9 Remove the extraneous | Good after fixes | Decoration is confined to the hero; the avatar hues that meant nothing were removed (F-2); no gridline clutter (dotted, low contrast). |
| H10 Dataset reduction | Good | Rider search, team project, minimum Tours, "finished the latest Tour", terrain focus, and the final classification and the Riders list are paged ten rows at a time, so no panel changes size (D-58). The finder reaches every rider and team project, and the default minimum is one Tour, so nobody is hidden by a filter (D-44, D-45). |

Nielsen's ten heuristics add no separate finding: system status is shown (counts, edition, pinned riders), the vocabulary is the sport's own (lanterne rouge, Grand Départ), and Undo and Clear all give user control and freedom; the sixth pin replaces the oldest, which prevents a long list of lines.

**Shneiderman's mantra.** Overview first: edition tabs with the twelve winners and the hero. Zoom and filter: edition, terrain, jersey, rider filters. Details on demand: tooltips, cards, the stage cards.

**Findings and fixes.**

| ID | Heuristic | Before | After | Test |
|---|---|---|---|---|
| F-1 | H1, H6 | In the top-ten list the winner's bar was full width and the tenth rider's bar also, so one length meant "total time" in one row and "gap" in the others. | The winner is a 7 px marker at zero; every other bar is 100 · gap / (tenth rider's gap) on one scale; the "i" note says so (D-38, D-59); with pages of ten the scale is set by the last rider on the page (D-58). | "final classification: …" |
| F-2 | H6, H9 | Avatar hue came from a hash of the team name and had no meaning; holder bands in the stage strip reused four terrain hues for "which holder". | Avatars are neutral slate; holder bands are the jersey colour (final winner), grey (others) or dark (none); pinned holders are outlined (D-37). | "stage strip: …" |
| F-3 | H6 | With nothing pinned, the featured rider's card had a different colour from his line. | One identity colour per charted rider in the line, card, avatar, chip and every highlight (D-37). | "colour identity …" (two states) |
| F-4 | H1 (uncertainty, ethics check 6) | The 95 % interval of the level was text only ("range 87–100 %"). | A bar on a 0–100 % track with the level marked, a text alternative and a definition on hover or focus (D-39). | "uncertainty: all 681 cards …" |
| F-5 | H1 (ethics check 2) | The six sparklines had no scale. | The smallest and largest values are labelled on the curve, clear of the year labels (D-38). | "sparklines: …" |
| F-6 | H4, H7 | Help at the foot of the page; Level defined only there. | Help button in the sticky bar; Level defined beside the heatmap, in a tooltip and under the line chart (D-39). | "orientation: …", "help: …" |
| F-7 | Defect found while testing | Tooltips of the D3 charts (sparklines, field spread, course bars, level lines) showed the markup as text ("&lt;b&gt;2018 · Winning margin&lt;/b&gt;"). | Fixed at the source: the helper returns the raw markup for attributes set from D3. | "tooltips: …" |
| F-8 | Defect found while testing (the new check at 390 px in every edition) | In the editions with nine-rider teams (2015, 2016) the Teams panel was 2 px wider than the phone screen, so the whole page scrolled sideways. The earlier test looked at the latest edition only. | On phones each team row puts the blocks under the name; the test now loads all 12 editions at 390 px. | "390 px: no horizontal scroll … in any of the 12 editions" |
| F-9 | Defect found while testing (input from outside) | An address such as `?s=__proto__` made the Riders list throw: the sort key was looked up in an object, so inherited names passed the check. | The key is compared with the list of valid keys, and unknown or out-of-range values of every parameter are ignored (D-52). | section 3c: hostile query |
| F-10 | H2 (target size, WCAG 2.5.8) | The four example links in the help were inline text 17 px high. | Buttons at least 34 px high in a row of their own (D-52). | "targets" at 1440, 768 and 390 px |
| F-11 | Defect found only with a real touch test | On a touch screen the browser's follow-up mouse events hid the tooltip and the click pinned the rider; synthetic touch events had passed. | A tap only inspects: follow-up events are ignored for 700 ms, the click is swallowed and scrolling closes the tooltip (D-56). | section 3c: touch |
| F-12 | H2, H6 | Right after a rider was picked in the finder, Ctrl+Z did nothing because the focus stayed in the empty box; pinned labels in the field-spread chart overlapped and two riders could share one surname label (YATES). | In an empty finder Ctrl+Z reaches Undo (D-54); labels are stacked and take an initial when surnames collide (D-56). | section 3c: keyboard, label collisions |
| F-13 | H1 (context) | Each headline figure stood alone; the twelve-Tour comparison was far below. | A strip of 12 dots and a caption in words (D-62). | "headline figures in context: …" |
| F-14 | H1, H4 (the scale stated) | The bars of the final classification use the scale of the last row of the page, said only in the note. | The scale is written above the rows (D-65). | "final classification: the line above the rows …" |
| F-15 | Task: summarise a distribution, across editions | The cross-edition block compared sums and rates, never the shape of the field. | Field spread, 12 Tours (D-63). | "field spread, 12 Tours: …" |
| F-16 | Task: browse the order of the stages | Course design adds kilometres but loses the order of the stages. | Course profile, 12 Tours (D-66). | "course profile: …" |
| F-17 | Task: compare riders by terrain | Stage wins by terrain existed only inside rider cards. | Who wins where (D-64). | "who wins where: …" |
| F-18 | Defects found while testing the new panels | The scale line wrapped at 320 px on pages whose gap passed an hour, so the panel grew by 18 px; a last-finisher label wider than its column sat on the yellow frame at 390 px and failed the contrast check. | The line never wraps (its left text is cut first); on narrow screens the label is the number alone, with a dark outline (D-65, D-63). | "320 px: …", "390 px: WCAG AA contrast …" |

## 5. Ethics checklist (seven questions)

The questions follow what Tufte (1983) and Cairo (2019) ask of a chart that is not to mislead: where the data come from, where the axes start, what the denominator is, which window is shown, what the geometry encodes, how uncertain the figures are and whose interest the page serves.

1. **Source.** Classifications, stage winners, jersey holders and towns: letour.fr results as mirrored by LeTourDataSet (MIT); lengths, dates and terrain: Wikipedia (CC BY-SA 4.0); all in the footer and in `docs/DATA_SOURCES.md`.
2. **Axes.** Bars start at zero (stage winners, course design, classification gaps); lines and sparklines do not, and say so by showing their values (axis ticks, or labelled smallest and largest values).
3. **Denominator.** Level is a share of the finishers of that year; the field size changes between 135 and 174 and is printed in every tooltip ("rank 4 of 158").
4. **Window.** 2015–2026 only, because the open results data used here start there; stated in the README and the page.
5. **Geometry.** Position and length carry numbers; area and angle are not used for values; the heatmap colour carries a rank that is also printed. On the route map position carries place only, the lines are straight and are not routes, and the panel says so.
6. **Uncertainty.** The level carries a 95 % interval (drawn on each card). Only finishers have a rank, so riders who abandoned are absent from the level (survivorship), as the page says.
7. **Interest.** An unofficial hobby project, not affiliated with ASO, the Tour de France or any broadcaster; no advertising, no tracking, no network requests.

## 6. Photos and logos are not used (D-36)

The owner asked to include official rider photos and team logos only if they are available and make the dashboard better. Neither condition holds. Photos belong to photographers and agencies and show identifiable people; team logos are trademarks and artwork that Wikimedia and similar sources mostly hold as non-free files, usable only inside their own pages (a few simple logos may be public domain in some countries, which is neither uniform nor settled, and the trademark would remain). There is no source that covers all 681 riders and 112 team strings, so a partial set would create two classes of rider and break the uniform-data rule (D-20). The page makes no network requests and its content-security policy forbids external images; embedding 681 photographs would add megabytes and still need licences. No task needs a face: riders are recognised by name, team text and the identity colour. The avatar circle with initials is where a photograph would go if the owner later holds the rights.

## 7. Route map (D-40, D-41, D-42)

**Task it serves.** "Where did each stage go, and how different is the geography of the twelve Tours?" The strip says how long, how hard and who won; the map adds the where: a Grand Départ abroad (Utrecht, Copenhagen, Florence, Barcelona), the sweep from Brittany to the Alps, the Pyrenean block, the finish in Paris. The course-design chart cannot show any of this. Rules applied: match the view to the task, do not hide context, and say what the lines are (Munzner, 2014; Tufte, 1983).

**What is drawn.** One map per edition, following the edition tabs, with the 21 stages listed beside it (below it on phones).

| Element | Encoding | Why |
|---|---|---|
| Stage | Straight line from the start town to the finish town, terrain colour (D-37) | The data hold two towns per stage, not a route. A line between them is exactly what is known; a drawn road would be invented detail. |
| Finish | Disc in the terrain colour with the stage number in black (contrast 6.5 : 1 or better on all five colours) | The number links map, list and strip and gives the order of the days without arrows. |
| Start | Small open dot, drawn only where the start is not already under the previous finish | Direction reads from dot to number; hidden duplicates keep the map calm. |
| Circuit | Dashed ring around the disc, no line | 16 stages start and finish in one town (eight time trials, eight loops); a zero-length line would vanish. |
| Crowded finishes | Moved apart (at most 25 px) on a ring of candidate positions; thin leader and dot mark the true position | Overlap would hide stages (the Alps in 2015, 2022 and 2024); the leader keeps the position honest. |
| Context | Neighbouring countries in a dark fill, France lighter; reference towns in grey; five mountain ranges in spaced italic capitals; the Grand Départ in bold white | The reader finds Paris, Lyon or the Pyrenees without a legend. Labels are placed greedily and dropped when they would touch a disc or another label (a test checks that none does). |
| Pinned winners | Ring in the rider's identity colour and his surname beside the disc | The cross-panel link of the whole page (D-37). |

**Projection and scale.** Lambert conformal conic, fitted to the towns of the edition, with its standard parallels at one sixth and five sixths of their latitude range. Conformal: shapes and angles are true locally, which matters for recognising coastlines and for reading direction; areas are distorted slightly, which does not matter because none is compared. The scale bar is one degree of latitude (111.19 km) measured at the middle of the map; at every stage town of the 12 maps the local scale differs from it by at most 0.7 % (tested). The bar holds within one map, not between editions, which the help text says.

**Interaction.** Hover or focus on a list row, a disc, a line or a stage card of the strip highlights the same stage everywhere, draws the route in white with both town names, and shows the tooltip (stage, date, two towns, length, terrain, winner). Click pins the stage winner (the same pin as in every other panel); the terrain buttons under the map focus a terrain on the map, the list and the strip together; Reset clears the focus. Teams that won a team time trial and winners outside the rider table have no one to pin: their rows are not buttons. With the keyboard, Enter pins and Space unpins on the focused row; the redraw puts focus back on the same row, and the highlight and tooltip of a keyboard-focused element are restored whenever the pointer is over nothing (browsers send a stray `mouseover` after a redraw), so they stay until focus moves.

**Accessibility.** The SVG is one image with a text alternative (edition, first and last town, what the lines are); the discs are not tab stops, because the 21 list rows say the same in text and take the keyboard and the screen reader (labelled group, one `aria-label` per row). Terrain is told by colour, by the icon and name in the list and by the tooltip; the map itself uses colour and number, so it relies on the CVD-checked palette (the five terrain colours stay at least 8, 15 and 25 ΔE apart under the three simulated deficiencies, `docs/METHODOLOGY.md` §7) and on the list for the second channel. All map text is at least 12 px at every width; the map is drawn at 1:1 (not rescaled) at 390, 768 and 1440 px.

**What the map does not claim.** It is not a route: ten stages are many times longer than their line (mountain loops, Paris circuits) and transfers between stages are not drawn. Positions are rounded to about 1 km, and 20 of the 322 are placed by hand to about 3 km. Distances are never read from the lines; lengths come from the stage table.

## 8. Limits

No user study, one evaluator, no usability timing. The terrain colours and the identity colours share four hues (they are never fills of the same mark, and the identity colour always comes with a name); a palette of more than ten distinguishable hues would be needed to separate them completely. Level is a classification measure, not a measure of overall quality; the page says so. The route map draws straight lines between towns: it cannot show the road, the loops or the transfers, and a viewer who ignores the caption could read the lines as routes. Terrain on the map is colour and number only; shapes or icons on the discs would be too small to read. Tooltips are not hoverable (WCAG 1.4.13 asks for that; they hold only text that also exists in the cards and the table, and Esc dismisses them), the finder is the browser's own `<datalist>` and looks different in each browser, and the field-spread chart is one tab stop with its own keys (arrows, Home and End, Enter pins; D-60) instead of 150. The page of a list is not kept in the address, and the bars of a classification page use that page's own scale (a common scale across pages would flatten the top ten). The browser tests run in Chromium only, with touch emulated and real taps on its touch context; no Safari, Firefox or physical phone was used. The audit of expected interactions (`docs/INTERACTIONS.md`) was done by the author with Claude's help against the literature; no user was observed.

Since the cross-edition panels of D-62 to D-67 were added: the dots under the headline figures are context, not a scale (no axis; the exact figure is printed and the tooltip gives the range), near-ties go to a second row and exact ties overlap; the boxes of the field spread use the full range, so they say nothing about outliers; the squares of Who wins where can be inspected by hover or tap but are not tab stops (each row is one button and its label gives the counts); the dots on the course profile need a white ring because rider and terrain hues coincide; the bars of the final classification keep a per-page scale, now written above the rows; correlation between course design and the closeness of the finish is not shown, because twelve editions cannot support it.

## 9. Interaction idioms, adopted and not adopted

The selection bar (D-46, D-49), the finder (D-45) and a set of smaller fixes came from reading the page against the heuristics above and against the expected interactions audited in `docs/INTERACTIONS.md`. Where the page covers each interaction idiom (the codes in brackets are the expectations of that audit):

| Idiom | Where this page covers it |
|---|---|
| Details on demand (Shneiderman, 1996) | Tooltips and cards (A1) |
| Selection | Pinned riders and teams, chips in the selection bar (B1, D-46) |
| Search | The finder (B3, D-45) |
| Filtering | Minimum Tours, finished the latest Tour, jersey, terrain (B4) |
| Brushing | Not provided (G4, D-57) |
| Linking | The same rider is highlighted in every panel (A2) |
| Drill-down, roll-up | Edition tabs and clicks on the cross-edition charts (C2) |
| Annotation | Median and last-finisher markers, direct labels (A5) |
| Undo and history | Undo, Redo, the state in the address (D1, D2, D4) |
| Periodicity | Not applicable to the series (twelve yearly editions); the three-week rhythm inside one Tour is visible in the course profile (D-66) |

**Adopted** (the full list is D-49): a selection bar that keeps its height; focus never hidden behind a sticky bar; Esc and Ctrl/Cmd+Z; feedback in the bar rather than in a pop-up; a "Clear all" that returns the view to its defaults, the edition apart (D-70); correct plural forms in counts; a redraw once the fonts have loaded.

**Considered and not adopted.**

| Idea | Why not |
|---|---|
| A click on empty space clears the selection | A hidden gesture that a scroll or a stray tap on a phone can trigger; Esc, Clear all and Undo already do it and are visible. |
| Contrast by APCA | The WCAG 2.2 ratios are what the audit sources test against (S11, S12 in `docs/INTERACTIONS.md`); APCA is a candidate for a later WCAG version. All text is measured with the 2.x ratio. |
| Redraw only the panels that changed | A full redraw takes about 32 ms (median of 25 runs, 50 ms at worst, headless Chromium in a cloud container, at 1440 and at 390 px), about two frames at 60 Hz; partial updates would need a map of what each panel depends on, for no visible gain. |
| `scrollbar-gutter: stable` | It removes one cause of a width change but not the others (late fonts, a phone turned sideways); the `ResizeObserver` redraw handles all of them (D-48). |
| A tooltip on the trend line of every row | Each year cell and the Level bar already carry their own tooltip; a third over the same place would hide them. |
| A custom list for the finder | The browser's own `<datalist>` gives keyboard, screen-reader and phone behaviour with no code of ours (D-45); the cost is a look that cannot be styled. |
| Two search boxes, one for riders and one for teams | A split would save 99 letters over 681 riders (0.15 a name) and none for the 31 teams, which the shared list already shows first, and would take about 230 px from the chips in the sticky bar (D-69, `tools/finder_stats.py`). |

## 10. Chart choices and alternatives considered

The cross-edition panels added in D-62 to D-66 were each weighed against other ways of drawing the same task. The reasoning rests on the ranking of visual channels by accuracy (Cleveland and McGill, 1984; Munzner, 2014, chapter 5): position on a common scale is read most accurately, then length, then angle and area, then colour. Wherever a mark is only an overview the exact figure stays printed.

| View | Task | Drawn as | Considered and not used | Why |
|---|---|---|---|---|
| Headline figures in context (D-62) | Compare one Tour's figure with the other eleven | A strip of 12 dots on the figure's own scale, and a rank in words | End labels; a rank-only strip; a sparkline per tile; colour | Position on a common scale is the most accurate channel and the rank in words the least ambiguous summary; the others add height or text for no information. |
| Field spread, 12 Tours (D-63) | Summarise the distribution of the field in each Tour and compare the twelve | One box per Tour (quartiles and median) and a thin bar from the winner to the last finisher, on one axis | A violin or ridgeline; a beeswarm; whiskers at 1.5 × IQR | A density needs a bandwidth, a free parameter on 133 to 176 values; about 1,800 points are noise; the 1.5 × IQR rule (Tukey, 1977) would turn the gruppetto into dozens of outliers. Quartiles are type 7 of Hyndman and Fan (1996). |
| Who wins where (D-64) | Compare riders by stage wins on each terrain | One row per rider of unit squares in terrain colours, from one baseline | A stacked bar; a pie; a treemap | Aligned squares are counted from one baseline; in a stack only the bottom segment shares one, and angle and area are read less accurately. |
| Bar scale of the classification (D-65) | Read the gaps of the ten rows on a page | The scale written above the rows | One scale for all pages | On the first page the bars would use 2 % to 9 % of the width and could no longer be told apart; the field spread is the common-scale overview (overview and detail, Cockburn et al., 2009). |
| Course profile, 12 Tours (D-66) | Browse the order of the stages and compare the shape of the Tours | A matrix: a row per Tour, a cell per stage, in terrain colours, with the rest days as gaps | A switch inside Course design; a calendar heatmap | Rows share one stage axis, so a stage compares down the page (small multiples, Tufte, 1990; Munzner, 2014, chapters 7 and 12); the cells are stages, not dates; a switch is a view state that needs Undo, an address parameter and tests. |

Choices confirmed by this comparison rather than changed by it: sorted bars with direct labels, a stack with the chosen terrain on the baseline (D-50), no pie or radar charts, no animated transitions. No user test has been run.

## 11. References

- Brehmer, M., Munzner, T. (2013). A multi-level typology of abstract visualization tasks. *IEEE Transactions on Visualization and Computer Graphics* 19(12), 2376–2385.
- Cairo, A. (2019). *How Charts Lie.* W. W. Norton.
- Cleveland, W. S., McGill, R. (1984). Graphical perception: theory, experimentation, and application to the development of graphical methods. *Journal of the American Statistical Association* 79(387), 531–554.
- Cockburn, A., Karlson, A., Bederson, B. B. (2009). A review of overview+detail, zooming, and focus+context interfaces. *ACM Computing Surveys* 41(1), article 2.
- Forsell, C., Johansson, J. (2010). An heuristic set for evaluation in information visualization. *Proceedings of the International Conference on Advanced Visual Interfaces (AVI 2010)*, 199–206. ACM.
- Harrower, M., Brewer, C. A. (2003). ColorBrewer.org: an online tool for selecting colour schemes for maps. *The Cartographic Journal* 40(1), 27–37.
- Hyndman, R. J., Fan, Y. (1996). Sample quantiles in statistical packages. *The American Statistician* 50(4), 361–365.
- Mackinlay, J. (1986). Automating the design of graphical presentations of relational information. *ACM Transactions on Graphics* 5(2), 110–141.
- Munzner, T. (2014). *Visualization Analysis and Design.* CRC Press.
- Nielsen, J. (1994, updated 2024). *10 Usability Heuristics for User Interface Design.* Nielsen Norman Group.
- Shneiderman, B. (1996). The eyes have it: a task by data type taxonomy for information visualizations. *Proceedings of the IEEE Symposium on Visual Languages*, 336–343.
- Tufte, E. R. (1983). *The Visual Display of Quantitative Information.* Graphics Press.
- Tufte, E. R. (1990). *Envisioning Information.* Graphics Press.
- Tukey, J. W. (1977). *Exploratory Data Analysis.* Addison-Wesley.
- WCAG 2.2 (W3C Recommendation, 2023) and Chartability (Elavsky, Bennett, Moritz, 2022) are cited with their sources in `docs/INTERACTIONS.md`.
