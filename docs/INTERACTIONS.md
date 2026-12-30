# Expected interactions: catalogue and audit

What a viewer of an interactive dashboard can reasonably expect to be able to do, where each expectation comes from, whether this dashboard meets it, and what was decided when it does not. Sources date from 2007 to 2026 and were read on 22–24 December 2026; the weight is on 2020–2026 because expectations change from one generation of users to the next (§2). Decision IDs (D-xx) refer to `docs/DECISIONS.md`; the browser checks that guard each item are in `tests/smoke_dashboard.py` (section 3c holds the checks for what this audit added).

## 1. Method

1. **What "expected interactions" means here.** Actions a viewer assumes are available because comparable dashboards offer them: details on demand, selection, filtering, linked views, undo, and so on. No single list exists in the literature, so the catalogue below is built from the sources in §6 and not from one of them.
2. **Sources, newest first.** (a) What dashboards really contain: Bach et al. 2022, a survey of 144 dashboards (S1). (b) Current guidance and standards: UXPin 2026, Observable 2026, the Warp design system, Microsoft Learn on Power BI, WCAG 2.2, Chartability, Data Navigator, and Alfy 2025 on keeping state in the address (S6 to S13). (c) Research on how interaction is learned and felt: Molina León et al. 2026, Liang et al. 2026, Snyder et al. 2024, Dimara and Perin 2020 (S2 to S5). (d) Guidance on how much explanation an interface should carry and how long lists should be shown: the Nielsen Norman Group heuristics (updated 2024) and the SAP and Carbon design systems (S16 to S18), added in the second round. Two classical task taxonomies are included for completeness: Yi et al. 2007 and Heer and Shneiderman 2012 (S14, S15). An expectation is kept when at least two sources name it or a standard requires it.
3. **Audit.** Each expectation was checked against the code and in a browser (Chromium at 1440, 768 and 390 px; mouse, keyboard and touch), then given one status: **MET** (already there), **ADDED** (missing, built in this round and tested), **PARTIAL** (provided in a narrower form, said in the row) or **NOT PROVIDED** (deliberate, reason in the row).
4. **Limits.** One evaluator (the author, assisted by Claude) and no user test. Prevalence is not effectiveness: Bach et al. count how many dashboards contain a pattern, not whether it helps anyone. Vendor guidance (UXPin, Observable) is practice, not evidence.

## 2. How expectations changed

| Period | What the sources add | Source |
|---|---|---|
| 2007 | Seven intents of a viewer: select, explore, reconfigure, encode, abstract or elaborate, filter, connect | S15 |
| 2012 | The work around the analysis: record, annotate, share, guide; also coordinate and organise views | S14 |
| 2020 | Interaction includes actions that touch no data: undo and redo, recording, sharing, notes, arranging the interface | S2 |
| 2022 | Practice: pop-up details in 71 % of 144 dashboards, navigation 76 %, drill-down 55 %, parameters 52 %, personalisation 23 %, brushing and linking 18 %, annotations 10 %; the data source is named explicitly in 41 % and the update time in 64 % | S1 |
| 2023–2024 | Accessibility is part of the interaction: keyboard paths through marks, text equivalents, 24 px targets, no drag-only operations; touch needs its own way to inspect and a graceful way back | S11, S12, S13, S5 |
| 1994, updated 2024 | Recognition rather than recall, minimalist design, and help given in the place of use: an interface should need no additional explanation, and information that is irrelevant or rarely needed competes with what matters | S16 |
| 2020s | Long lists: paging for viewers who have a goal, compare items or need to know where they are; "load more" and endless scrolling for browsing. A control that makes the page longer moves everything below it | S17, S18 |
| 2025–2026 | The address as state; visible transformations and trust; natural-language questions and alerts in business tools; discoverability and in-place help treated as literacy; feedback after an action, but not "more is better" | S8, S7, S6, S3, S4 |

## 3. Catalogue and audit

Source tags refer to §6.

### A. Read and inspect

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| A1 | Details on demand: pointing at, focusing or tapping a mark shows its values | S1, S6, S9, S15 | MET | A tooltip on every mark and card; the same text opens on keyboard focus and by touch; Esc closes it; it flips at the window edges (D-49). |
| A2 | Linked highlighting: pointing at a rider highlights him in every panel | S1, S10, S15 | MET | One highlight for all panels; a rider keeps one identity colour everywhere (D-37). |
| A3 | Tooltip content can be dismissed, hovered and reached without a mouse | S9, S11 | PARTIAL | Focus shows it and Esc dismisses it. It is not hoverable (it ignores the pointer), so a user who magnifies the screen cannot move onto it; it holds only text that also exists in the cards and the table (D-57). |
| A4 | Direct labels, legends and colour keys, with legends that double as controls | S6, S9 | MET | Lines are labelled at their ends; the terrain legend is the terrain filter; the heatmap has its own gradient key; jersey and terrain icons repeat everywhere. |
| A5 | Annotation of what matters in a chart | S1, S14 | MET | Winner marked; median and last finisher marked and labelled (D-50); lanterne rouge named; pinned riders labelled without overlap (D-56). Notes written by the viewer are not provided (D-57). |
| A6 | A table equivalent of a chart ("show as table") | S9, S10, S12, S13 | ADDED | Every finisher of the chosen edition as a table (150 to 160 rows) under the classification, with Behind winner and a pin button per row (D-55). Other charts print their numbers on the marks or in tooltips; a table per chart was not added. |
| A7 | Say where the data come from, what they cover and when they end | S1, S7 | ADDED | Panel sub-texts and `docs/DATA_SOURCES.md` already gave sources; a coverage line in the footer now gives editions, stages, finishes, riders and the date of the last stage (D-57). |
| A8 | Show how a derived number was computed | S7, S3 | MET | Level is defined in its tooltip, in the Riders note and in the help; its 95 % interval is drawn (D-39); each chart names its measure on the axis or in the key ("Finishers beaten", "km", the colour key of the heatmap); the longer definitions are one click away (D-59). |

### B. Select, search, filter and sort

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| B1 | Select one or several items and see what is selected | S1, S14, S15 | MET | Up to six riders, any number of teams, one terrain, one edition; chips with a cross in the selection bar (D-46, D-49). |
| B2 | A selection summary with a count, removal of one item and clearing of all | S3, S5 | MET | Selection bar with chips, count and Clear all (Esc), which also returns the filters, sort and jersey to their defaults, the edition apart (D-70); a Reset button in each panel appears only when there is something to reset. |
| B3 | Search by name, with every item findable | S3, S6 | MET | A finder with 712 entries (681 riders, 31 team projects), insensitive to case and accents, with the names riders are known by (D-43, D-44, D-45). |
| B4 | Filters whose state is visible and whose effect is counted | S1, S3, S6 | MET | Toggles expose their pressed state, selects show their value (including the sort order), and the Riders panel states how many riders match. |
| B5 | It is clear whether a choice highlights or filters | S10 | MET | Pinned riders are highlighted everywhere; team and filter choices narrow the Riders list, the count line names the team, and pinned riders always stay listed above every page. |
| B6 | Sort a list by its columns | S14, S15 | ADDED | "Sort by" in the Riders panel: Level, best rank, Tours finished, name, or the rank in any one of the 12 editions (16 orders); the sorted column is marked; sort is part of the address and of Undo (D-53). |
| B7 | Return a panel to its defaults | S5, S6 | MET | Per-panel Reset, which also restores the sort. |
| B8 | Choose a date range | S6 | NOT PROVIDED | Time is the edition, twelve discrete tabs. The cross-edition panels always show all twelve, so a range would hide the comparison they exist for. |

### C. Navigate and drill

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| C1 | Move between views and sections without losing one's place | S1, S6 | MET | Edition tabs (arrow keys), jump links to the two groups of panels, sticky bars whose height the scroll padding follows (D-47, D-49). |
| C2 | Drill down from overview to detail and back | S1, S6, S15 | MET | Hero, then classification, then every finisher; a click on a point of a cross-edition chart opens that edition; stage strip to stage card; rider chip to rider card. |
| C3 | Progressive disclosure and paging: show more without losing one's place | S1, S6, S17, S18 | MET | The classification and the Riders list show ten rows at a time with first, previous, next and last buttons and the range stated ("Positions 11–20 of 150"); the panels keep exactly the same size on every page, so nothing below them moves; the help, the table of finishers and the "i" notes stay closed until opened (D-58, D-59). It replaces "Show 30 more", which made the Riders panel grow to as many as 681 rows. |
| C4 | Pan and zoom | S14, S15 | NOT PROVIDED | No continuous axis needs it: each chart fits its data, the route map is fitted to each edition, and the layout is tested from 1440 to 390 px. The one dense chart is read by pointing, by touch, or in the table (D-57). |

### D. Recover, remember and share

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| D1 | Undo the last action | S2, S3, S5 | MET | Undo button and Ctrl/Cmd+Z, 60 steps (D-49). |
| D2 | Redo what was undone | S2, S5 | ADDED | Redo button, Ctrl+Shift+Z or Ctrl+Y; a new action empties the redo list; while the finder holds text, Ctrl+Z edits that text (D-54). |
| D3 | Start again in one step | S5, S6 | MET | Clear all (selection, filters, sort and jersey; the edition stays, D-70) and the per-panel Reset. |
| D4 | The address holds the view: bookmark it, reload it, return to it | S6, S8, S10 | ADDED | Edition, pinned riders and teams, terrain, jersey, minimum Tours, "finished the latest Tour" and sort are written to the query string with `replaceState`; defaults are left out; unknown or out-of-range values are ignored (D-52). |
| D5 | Share the current view | S2, S6, S8 | ADDED | A Copy link button, confirmed in the status line. It is useful once the page is hosted; on a local file the link only works on the same computer. |
| D6 | Export the data behind a view | S2, S6, S10 | NOT PROVIDED | Deliberately not offered (D-68). The page is a read-only view of public results: a download would make it a data source of its own, with a file format, escaping rules and a licence to keep in step with every panel. The figures on screen, the table of every finisher and the link to the view are the record. A CSV of the classification and of the Riders list, built in the first round (D-55), was removed on the owner's review. |
| D7 | Ready-made starting points | S3, S10 | ADDED | Four example views in the help, as links (D-52). |
| D8 | Keep notes or a record of the exploration | S2, S14 | NOT PROVIDED | The page stores nothing (no cookies, no storage, no network: `docs/SECURITY.md`). The address is the record. |

### E. Learn the interactions

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| E1 | Help in the place of use | S3, S6, S16 | MET | A "How to read this" button in the sticky bar; "i" notes in the three panels that need a definition; definitions on hover and focus; one-line hints only where an action cannot be guessed ("Click a stage to pin its winner"). |
| E2 | Visible cues for what can be clicked | S3, S5 | MET | Pointer cursor, hover and focus outlines, buttons that look like buttons, and the one-line hints that remain. |
| E3 | Example workflows | S3 | ADDED | "Try these views": four links that set the whole view and scroll to the top, with a "Showing: …" message (D-52). |
| E4 | Confirmation after an action, at moderate intensity | S3, S4 | MET | One line in the selection bar and a polite live region say what changed ("Added …", "Link copied", "Showing: …"); no animation beyond a brief nudge on Undo, switched off under reduced motion (D-49). |
| E5 | The current state is always visible | S3 | MET | Chips, selected tab, scope tags ("edition" or "all 12 editions"), filter values. |
| E6 | Platform conventions | S3, S11 | MET | Esc, Ctrl/Cmd+Z, Ctrl+Shift+Z, Tab and the arrow keys do what users expect, and the help lists them. |
| E7 | More than one way to do the same task | S3 | MET | A rider can be pinned from the panels, the finder and the table. |
| E8 | The interface needs little explanation | S3, S6, S16 | ADDED | Labels, keys, axis titles and direct labels carry the meaning; what stays on the page is at most one short line per panel (no line over 18 words, no more than 70 words in all, which a test enforces). Method and definitions are on demand, in "i" notes and in the help; short data caveats stay visible ("straight lines, not the roads taken"). See D-59. |

### F. Platform and access

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| F1 | Everything operable by keyboard | S9, S11, S12, S13 | ADDED | Every control and card is a tab stop, and the Field spread chart is one more: ← and → move one position, Shift with an arrow or Page Up and Page Down ten, Home and End the ends, Enter pins the rider; a guide line and the tooltip follow, the rider is announced, and Esc closes them (D-60). It was PARTIAL in the first audit. |
| F2 | Touch has an equivalent of hover | S5, S9 | ADDED | A tap or drag on the field-spread chart reads the finisher under the finger, with a guide line and a tooltip above the finger; the mouse events a browser adds after a tap neither hide it nor pin the rider; scrolling closes it (D-56). Other marks show their tooltip on tap. |
| F3 | Targets of at least 24 px (WCAG 2.5.8) | S11 | MET | Every interactive element is measured at 1440, 768 and 390 px (the pager and "i" buttons are 30 to 36 px); the example links were 17 px high and were restyled as buttons; the thin bars of the field-spread chart are read through the chart as one control (F1) and in the table. |
| F4 | Focus is not hidden by sticky bars (WCAG 2.4.11) | S11 | MET | Scroll padding follows the measured height of the bars; tested. |
| F5 | Nothing needs dragging (WCAG 2.5.7) | S11 | MET | Touch inspection works by tap as well as by drag. |
| F6 | Works from phone to desktop | S5, S6 | MET | Layouts tested at 1440, 768, 390 and 320 px in all twelve editions, with no sideways scroll (WCAG 1.4.10 asks for 320 px); the classification changes its row layout when its own panel is narrow, and the pagers wrap without changing height (D-61). |
| F7 | Reduced motion is respected | S4, S11 | MET | Smooth scrolling and the nudge are switched off under `prefers-reduced-motion`. |
| F8 | Colour is not the only channel; text alternatives; contrast | S11, S12 | MET | Icons and labels repeat every colour; WCAG AA contrast is measured on all text, including text over gradients. |
| F9 | Status changes are announced | S11 | MET | Polite live regions (WCAG 4.1.3). |
| F10 | Page language is declared | S11 | MET | `lang="en-GB"`. |
| F11 | Print or save as PDF | S6 | NOT PROVIDED | There is no print stylesheet: the page is a dark screen document with sticky bars. The link is the sharing format (D-57, D-68). |

### G. Newer expectations in business tools

| ID | Expectation | Sources | Status | How this dashboard meets it, or why not |
|---|---|---|---|---|
| G1 | Ask questions in natural language | S6, S7 | NOT PROVIDED | A static page cannot call a model without a network request, which the security policy forbids (CSP, no external requests). The finder, the examples and the sort answer the questions this data set holds. |
| G2 | Alerts and notifications | S6 | NOT PROVIDED | The data are a closed historical record. |
| G3 | Personalised or rearrangeable layout | S1, S6 | NOT PROVIDED | A fixed narrative order (overview, comparison, riders) is part of the design; a "custom view" is served by the shareable address (D-57). |
| G4 | Brushing: drag a region to select | S1, S15 | NOT PROVIDED | WCAG 2.5.7 asks for a way that needs no dragging; the table, the sort and the filters give the same results, and hover and touch inspection cover the dense chart (D-57). |
| G5 | Live data and refresh | S6, S7 | NOT PROVIDED | The data set is static; the footer states when it ends. |
| G6 | Collaboration and comments | S6, S14 | NOT PROVIDED | A single-user static page; the link is the unit of sharing. |
| G7 | Rich "juicy" animation as feedback | S4 | NOT PROVIDED | Not adopted. The third study of S4 found no reliable effect of feedback intensity on engagement, aesthetic experience or task performance, and participants described a trade-off between reinforcement and distraction. |

## 4. Result

**54 expectations audited in two rounds: 30 were already met, 11 were added (9 in the first round, 2 in the second), 1 is partly met and 12 are deliberately not provided.** The partly met item is A3 (tooltips are not hoverable); it has an equivalent route and is listed under known limits. F1, partly met in the first audit, is now provided by the keyboard route on the field-spread chart (added in the second round, with E8). C3 was already met by "Show 30 more"; the second round replaced that mechanism with pages (D-58). Of the 12 items not provided, 7 are expectations of business-intelligence tools (group G) that do not fit a static, offline page; the others are a date range (B8), pan and zoom (C4), saved notes (D8), print (F11) and export (D6, removed again by D-68).

**Gaps found and closed in the first round** (each has browser tests in section 3c of `tests/smoke_dashboard.py`):

| Gap | Change | Decision |
|---|---|---|
| Nothing remembered the view, nothing could be shared | State in the address, Copy link, four example views | D-52 |
| No sort in the Riders list | "Sort by" with 16 orders | D-53 |
| Undo without Redo | Redo button and shortcuts | D-54 |
| No table equivalent, selected riders below the top ten were invisible | Table of every finisher, a "Selected rider(s)" block under the classification | D-55 |
| A CSV export of two views, built after the audit | Removed on the owner's review: the page stays read-only | D-68 |
| The dense chart could not be inspected by touch; pinned labels overlapped; two riders could share a surname label | Touch inspection, label stacking, initials when surnames collide | D-56 |
| The data coverage was not stated on the page | Coverage line in the footer | D-57 |

**Gaps found and closed in the second round** (prompted by two principles: a dashboard should explain itself, and its format should not change while it is used):

| Gap | Change | Decision |
|---|---|---|
| "Show 30 more" made the Riders panel grow without bound (to 2,264 px with 30 rows, and on to 681 rows) and moved every panel below it | Pages of ten in the classification and the Riders list; both panels keep the same size on every page; pinned riders stay on top of every page | D-58 |
| About 385 words of explanation stayed on the page for every viewer, much of it saying what a chart does or how it was built | One short line at most per panel, axis titles and keys instead of sentences, three "i" notes and the help for the rest, and a test that caps the text | D-59 |
| The field-spread chart could not be read or used from the keyboard | One tab stop with arrow keys, a guide line and an announcement | D-60 |
| At 320 px the header, the comparison cards and the rider cards made the page scroll sideways | Reflow fixed and tested | D-61 |

**Defects the new tests found in the new features**, fixed before release. First round: an address such as `?s=__proto__` crashed the Riders list (the sort key was looked up in an object, so inherited names passed the check; it is now compared with the list of valid keys); the example links were 17 px high; a real tap on a phone hid the tooltip and pinned a rider by accident, because browsers add mouse events after a tap (synthetic touch events had hidden this); Ctrl+Z did nothing right after a rider was picked in the finder, because the focus was still in the box. Second round: the panels were not the same size on every page, because a long name or a gap of more than an hour wrapped onto a second line (names are now cut with an ellipsis, gaps do not wrap, and the classification rearranges its rows when its own panel is narrow); a click outside an open note would also have pinned or unpinned whatever lay underneath (that click is now swallowed); the smooth scroll that follows an example link was occasionally cancelled by the layout change (it now starts two frames later); the page scrolled sideways at 320 px.

## 5. Known limits

- Tooltips ignore the pointer (not hoverable), see A3.
- The page of a list is navigation, like the scroll position: it is not part of the address or of Undo, so a copied link opens the first page, and changing a filter, the sort order or the edition returns to the first page (D-58).
- The bars of the classification are scaled within each page (the last row of the page is full width), so bars are compared within a page and the printed gaps across pages; the note says so (D-58).
- The "i" notes use the browser's Popover API (in current Chromium, Firefox and Safari since 2024). In an older browser the notes stay visible on the page, which is the old behaviour, not a failure.
- The finder uses the browser's own `<datalist>`: its look differs by browser and it cannot show team logos or counts; a custom listbox was left out to keep keyboard and screen-reader behaviour native (D-45).
- `replaceState` keeps the Back button for leaving the page; stepping through views is done with Undo and Redo (D-52).
- On a 390 px screen the 150 bars of the field-spread chart are about 2 px wide: inspection is by position, and the table is the exact route.
- No user test: the catalogue says what is commonly expected, not what these users did. A test with three to five people, using the four example views as tasks, is the obvious next step.

## 6. Sources

Read on 22–24 December 2026 (S16 to S18 on 24 December).

- **S1** Bach, B., Freeman, E., Abdul-Rahman, A., Turkay, C., Khan, S., Fan, Y., Chen, M. *Dashboard Design Patterns.* IEEE TVCG 29(1), 2023 (IEEE VIS 2022). https://arxiv.org/abs/2205.00757 and https://dashboarddesignpatterns.github.io/
- **S2** Dimara, E., Perin, C. *What is Interaction for Data Visualization?* IEEE TVCG 26(1), 2020. https://ieeexplore.ieee.org/document/8805424
- **S3** Molina León, G., Bach, B., Valentim, M., Elmqvist, N. *A Multiliteracy Model for Interactive Visualization Literacy: Definitions, Literacies, and Steps for Future Research.* CHI 2026. https://arxiv.org/abs/2602.09631
- **S4** Liang, S., Chen, M., Harrison, L. *Juicy Interactive Visualization: Evaluating How Excessive Feedback Design Shapes Visualization Engagement.* IEEE TVCG, 2026. https://arxiv.org/pdf/2610.08681
- **S5** Snyder, L. S., Rossi, R. A., Koh, E., Heer, J., Hoffswell, J. *Interaction Techniques for Exploratory Data Visualization on Mobile Devices.* EuroVis 2024 short papers. https://arxiv.org/abs/2404.11602
- **S6** UXPin. *Dashboard Design Principles: The Definitive Guide (2026).* https://www.uxpin.com/studio/blog/dashboard-design-principles/
- **S7** Observable. *State of BI and data analytics 2026.* 26 January 2026. https://observablehq.com/blog/state-of-bi-and-data-analytics-2026
- **S8** Alfy, A. *Your URL is your state.* 31 October 2025. https://alfy.blog/2025/10/31/your-url-is-your-state.html
- **S9** Warp design system, data visualisation foundations: interaction and keyboard criteria. https://warp-ds.github.io/docs/foundations/data-visualization/interaction
- **S10** Microsoft Learn. *Change how visuals interact in a Power BI report* and *How visuals cross-filter each other.* https://learn.microsoft.com/en-us/power-bi/create-reports/service-reports-visual-interactions and https://learn.microsoft.com/en-us/power-bi/consumer/end-user-interactions
- **S11** W3C. *Web Content Accessibility Guidelines (WCAG) 2.2*, success criteria 1.4.13, 2.1.1, 2.4.11, 2.5.7, 2.5.8 and 4.1.3. https://www.w3.org/TR/WCAG22/
- **S12** Elavsky, F., Bennett, C., Moritz, D. *How accessible is my visualization? Evaluating visualization accessibility with Chartability.* Computer Graphics Forum 41(3), 2022. https://diglib.eg.org/handle/10.1111/cgf14522 and https://chartability.fizz.studio/
- **S13** Elavsky, F., Nadolski, L., Moritz, D. *Data Navigator*, a toolkit for keyboard and screen-reader navigation of charts. IEEE VIS 2023. https://dig.cmu.edu/data-navigator/
- **S14** Heer, J., Shneiderman, B. *Interactive Dynamics for Visual Analysis.* ACM Queue 10(2), 2012. https://queue.acm.org/detail.cfm?id=2146416
- **S15** Yi, J. S., Kang, Y., Stasko, J., Jacko, J. *Toward a Deeper Understanding of the Role of Interaction in Information Visualization.* IEEE TVCG 13(6), 2007. https://dblp.org/rec/journals/tvcg/YiKSJ07
- **S16** Nielsen Norman Group. *10 Usability Heuristics for User Interface Design* (1994, updated 30 January 2024): heuristics 6 (recognition rather than recall), 8 (aesthetic and minimalist design) and 10 (help and documentation). https://www.nngroup.com/articles/ten-usability-heuristics/
- **S17** SAP Design System. *When to Use Which Table Loading…* (title shortened here; customer-experience UX best-practice guide): pagination for goal-directed tasks, comparing across pages and orientation; "load more" and endless scrolling for browsing. https://www.sap.com/design-system/cx-ux-best-practice-guide/patterns/table-loading-behavior
- **S18** Carbon Design System (IBM). *Pagination: usage*: use when there is too much data for one view; range text with the total, current page, previous and next. https://carbondesignsystem.com/components/pagination/usage
