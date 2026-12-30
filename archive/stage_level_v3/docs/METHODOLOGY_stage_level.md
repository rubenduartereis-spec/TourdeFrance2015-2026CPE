# Methodology

What is measured, how, and how far to trust it. The decision log with justifications is `DECISIONS.md` (IDs D-xx below).

## 1. Unit of analysis
One row per rider and stage: rank `r` among `N` classified riders, terrain class, team project, age (completed years), edition and stage number. Only results are used. Time gaps are not used as performance, because part of them is administrative (the 3-second sprint rule, the 3 km rule, bonus seconds; `research/RESEARCH_NOTES.md` §1), which makes ranks the safer base (D-01).

## 2. Percentile and normal score
- **Display:** `P = 1 − (r − 1)/(N − 1)`, the share of the field beaten (1 = winner, 0 = last classified). Ties take the mid-rank, so the mean of `P` in every stage is exactly 0.5 (tested).
- **Reference model only:** Blom normal scores `z = Φ⁻¹((N − r + 5/8)/(N + 1/4))`.
- DNF, DNS, OTL and DSQ get no `P`: abandoning is not a finishing position (D-02). Team time trials are excluded because the rank belongs to the team. Consequence: the data hold survivors only, and riders who leave early after good stages are flattered.

## 3. Terrain classes
Flat, hilly, mountain, individual time trial. Wikipedia's "medium mountain" counts as hilly and "high mountain" as mountain (D-07). Precedence: documented override > Wikipedia stage table > legacy table. Where sources disagree (six stages: 2015 s3, s8, s10, s15; 2018 s9; 2019 s12) the stage is drawn with a dashed outline in the stage strip. Sensitivity: replacing the final labels by the legacy ones would change the dominant profile of 29 of 522 riders (5.6 %); Wikipedia-only labels would change 5 of 522 (1.0 %) (`validation/label_sensitivity.csv`).

## 4. Rider metrics (computed in the browser, again after every filter)
For rider `i` with `n_i` stages, mean `m_i` and variance `s_i²` of `P`:
- **Level.** One-way random-effects (method-of-moments) shrinkage, fitted separately per terrain: `σ²_w = Σ SS_i / Σ (n_i − 1)`; `μ` = mean of the `m_i`; `τ² = max(0, Var(m_i) − mean(σ²_w / n_i))`; `B_i = (σ²_w/n_i) / (σ²_w/n_i + τ²)`; `level_i = B_i·μ + (1 − B_i)·m_i`; posterior sd `√(B_i·τ²)`. Riders with few stages are pulled towards the field; time trials (one to three per edition) are pulled hardest.
- **Consistency** = `1 − s_i² / (m_i (1 − m_i))`. The denominator is the largest variance a [0, 1] variable with mean `m_i` can have, so 1 = identical relative result every stage and 0 = all or nothing; for a Beta distribution with precision φ it equals φ/(φ + 1) (D-04). Plain standard deviation would call a rider who is always last "consistent".
- **Peak** = 90th percentile of `P`. The maximum is avoided: it grows with the number of stages, so busy riders would win by exposure.
- **Specialisation** `d_ik` = shrunk level in terrain `k` minus the rider's own mean over the terrains shown. Dominant profile = the terrain with the largest `d_ik` if it is at least 0.08, otherwise all-rounder (a judgement-call threshold). Terrain plane: x = `d_mountain − d_flat`, y = `d_itt`.

## 5. Three weeks: fade and build
Blocks are split at the real rest days, derived from the stage dates (the last two rest days of each edition: after stage 9 or 10 and after 15 or 16; the early transfer rest day of 2022 is ignored) (D-05). For riders with stages in both blocks, fade/build = mean `P` in the third block minus the first, in percentile points, with a standard error from the stage-to-stage variance. The spread of true differences is `tau = √(max(0, sd² − mean SE²))`, and reliability = `tau² / (tau² + mean SE²)`. Week 3 against week 1, 509 riders: sd 10.2, mean SE 8.6, `tau` ≈ 5.5 points, reliability ≈ 29 %. Most of the visible differences between riders are noise, and the panel says so (D-06).

## 6. Finish types
Where stage times exist: `k` = riders with the winner's time, `m` = gap of the best rider outside that group. Bunch: `k ≥ N/2`. Reduced bunch: `6 ≤ k < N/2`. Solo: `k = 1` and `m ≥ 5 s`. Otherwise break or small group. Only 2025 has times today; the local import (`LOCAL_DATA_RUN.md`) adds them for the other editions.

## 7. Validation of the model
The browser uses the method-of-moments estimator because it stays exact under every filter. A hierarchical REML model (`src/tdfmetrics.py`: rider + rider×edition + rider×terrain on Blom scores, BLUP predictions with posterior sd) is the reference, and both were checked out of sample (`validation/`):

| Check | v2 shrinkage (browser) | REML (reference) |
|---|---|---|
| Leave-one-edition-out, weighted MSE | 0.2890 | 0.2849 |
| Skill against a terrain-only baseline | 0.512 | 0.519 |
| Forward-chaining, weighted MSE | 0.3127 | 0.3089 |

The gain is small, so the browser keeps v2 (D-03). Simulation (24 replicates, all converged): the recovered general ability correlates 0.73 with the truth on average, and the standardised errors of the random effects have mean ≈ 0 and sd ≈ 1.00, so the intervals are calibrated. File and column names in `validation/` come from the original run and some are Portuguese; the glossary is `validation/README.md`.

## 8. Identity, teams, ages
Riders are matched by a bag of name tokens (accents, ø, ł and word order ignored). Aliases are confirmed by hand in `data/raw/identity_aliases.csv`; the import only suggests them (D-16), because a wrong merge corrupts two careers. Team *projects* follow one licence across sponsor renames (D-14). Ages are completed years at the Tour; birth dates are never stored (D-10).

## 9. Limitations
1. **Ranks, not times.** In a bunch sprint the general-classification riders share the sprinters' time but not their rank, so flat percentiles describe sprinters; a domestique's mountain percentile can be the gruppetto's sprint.
2. Roles and team orders are unobserved (leader or helper).
3. Survivors only (see 2).
4. Editions are pooled although routes and fields differ.
5. Stage-level layers cover 2015–2019 and 2025 until the local import is run; ages and nationalities are missing for riders who are not in those sources.
6. Six terrain labels are disputed between sources.
7. 2019 stage 19 has no result (stopped by hail and a landslide), so it drops out.
