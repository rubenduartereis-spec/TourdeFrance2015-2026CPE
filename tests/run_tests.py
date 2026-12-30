"""Project tests: no network, no pytest needed.   Run: python tests/run_tests.py
Groups: 1 uniform data layer (dashboard/data.js) | 2 extracts against independent sources | 3 terrain labels and calendar |
4 privacy, security and language | 5 import kit and packaging | 6 route map: town coordinates, distance rule, base map.
Tests that need the private raw tables are skipped, not failed, when those are absent (for instance in a public clone).
Browser checks live in tests/smoke_dashboard.py."""
import base64, contextlib, csv, difflib, hashlib, io, itertools, json, os, re, sys, tempfile, textwrap, zipfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "src"), str(R / "tools")]
import tdfkeys as K, tdfnames as N, build_core as BC
res = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); res.append(bool(c))
def skip(m): print("SKIP " + m)
def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a, **k)
tok = lambda n: set(K.key(n).split())
same = lambda a, b: bool(a) and bool(b) and (tok(a) <= tok(b) or tok(b) <= tok(a) or BC.compat(K.key(a).split(), K.key(b).split()))     # 'Egan Bernal' ~ 'Egan Bernal Gomez', 'Dan Martin' ~ 'Daniel Martin'
YRS = list(range(2015, 2027)); JN = ["yellow", "green", "polka-dot", "white"]
aw = pd.read_csv(R / "data/raw/awards_v3.csv").fillna("")
txt = (R / "dashboard/data.js").read_text(encoding="utf-8").strip(); D = json.loads(txt[len("window.TDF="):].rstrip(";"))
E = {int(k): v for k, v in D["E"].items()}; A = {int(k): v for k, v in D["A"].items()}; RN = D["R"]; M = D["M"]

# ---- 1. the uniform data layer: only categories that exist for all 12 editions and every rider shown
EKEYS = {"km", "s", "f", "nt", "per", "wt", "dec", "lc", "rest", "gd", "gc", "tb", "st"}
ok(D["y"] == YRS and sorted(E) == YRS and sorted(A) == YRS, "data.js: 12 editions, 2015-2026, no gaps")
ok(set(D) == {"y", "R", "AL", "SH", "TN", "TP", "K", "PL", "PC", "NT", "E", "A", "M", "cov"}, "data.js has exactly the expected fields (no age, nationality, birth date, stage percentile or other partial category; AL and SH are the display-name aliases and surname labels)")
ok(all(set(e) == EKEYS for e in E.values()), "every edition carries exactly the same fields")
st = {y: E[y]["st"] for y in YRS}
ok(all([r[0] for r in st[y]] == list(range(1, 22)) and all(len(r) == 12 for r in st[y]) for y in YRS), "every edition has stages 1-21 with the same twelve fields (252 stages)")
miss = {j: [(y, r[0]) for y in YRS for r in st[y] if r[4 + j] < 0] for j in range(4)}
ok(not miss[0] and not miss[1] and not miss[3], "yellow, green and white holders are known after all 252 stages")
ok(miss[2] == [(2015, 1), (2015, 2), (2017, 1), (2022, 1)], "polka-dot holder is missing only on the four stages before the first mountain points were awarded")
ttt = sorted((y, r[0]) for y in YRS for r in st[y] if r[1] == 4); nowin = sorted((y, r[0]) for y in YRS for r in st[y] if r[2] < 0)
ok(ttt == [(2015, 9), (2018, 3), (2019, 2), (2026, 1)] and sorted(set(nowin) - set(ttt)) == [(2019, 19)] and set(ttt) <= set(nowin), "no stage winner only on the four team time trials (the team wins) and on 2019 stage 19 (stopped by hail and a landslide)")
ok(all(r[3] >= 0 for y in YRS for r in st[y] if r[2] >= 0 or r[1] == 4), "every stage winner has a team")
ok(all(r[1] in range(5) for y in YRS for r in st[y]), "every stage has a terrain class (flat, hilly, mountain, individual or team time trial)")
dts = {y: [pd.Timestamp(r[8]) for r in st[y]] for y in YRS}
ok(all(all(b > a for a, b in zip(d, d[1:])) and d[0].year == y == d[-1].year and 22 <= (d[-1] - d[0]).days + 1 <= 25 for y, d in dts.items()), "stage dates strictly increase within the edition's year and span 22-25 days (2020 ran from 29 August because of the pandemic)")
ok(all(len(E[y]["rest"]) == 2 and all((dts[y][s] - dts[y][s - 1]).days >= 2 for s in E[y]["rest"]) for y in YRS), "the two rest days of every edition sit where the dates jump by two days or more")
ok(all(5 <= r[9] <= 260 for y in YRS for r in st[y]) and all(abs(E[y]["km"] - round(sum(r[9] for r in st[y]), 1)) < 1e-6 for y in YRS), "stage lengths 5-260 km; route length = sum of the stage lengths")
sp = {y: E[y]["km"] / (E[y]["wt"] / 3600) for y in YRS}
ok(all(38 <= v <= 46 for v in sp.values()) and all(230000 < E[y]["wt"] < 400000 for y in YRS), f"winner's time and average speed are plausible for every edition ({min(sp.values()):.1f}-{max(sp.values()):.1f} km/h)")
npl = len(D["PL"]); ok(all(0 <= r[10] < npl and 0 <= r[11] < npl for y in YRS for r in st[y]) and all(D["PL"][E[y]["gd"][0]] == D["PL"][st[y][0][10]] and E[y]["gd"][1] == N.GRAND_DEPART_COUNTRY[y] for y in YRS), "start and finish towns are valid; Grand Depart = start of stage 1")
gc = {y: E[y]["gc"] for y in YRS}
ok(all(len(gc[y]) == E[y]["f"] and gc[y][0][2] == 0 and all(b[2] >= a[2] for a, b in zip(gc[y], gc[y][1:])) and len({g[0] for g in gc[y]}) == len(gc[y]) for y in YRS), "every classification lists all finishers: gaps from 0, non-decreasing, no rider twice")
ok(all(sum(t[1] for t in E[y]["tb"]) == E[y]["s"] and sum(t[2] for t in E[y]["tb"]) == E[y]["f"] and len(E[y]["tb"]) == E[y]["nt"] and E[y]["s"] == E[y]["per"] * E[y]["nt"] for y in YRS), "team table adds up: starters, finishers, teams and riders per team")
ok(all(1 <= t[3] <= E[y]["f"] and 0 <= t[2] <= t[1] for y in YRS for t in E[y]["tb"]), "team table: best rank within the field; finishers <= starters")
ok({y: (E[y]["s"], E[y]["f"]) for y in YRS} == BC.EXPECT_SF, "starters and finishers equal the independent bib-block count (all 12 editions)")
def lead(y):
    h = [r[4] for r in st[y]]; w = A[y][0]
    return next(i + 1 for i in range(21) if all(v == w for v in h[i:])), sum(1 for a, b in zip(h, h[1:]) if a != b)
ok({y: lead(y) for y in YRS} == BC.EXPECT_DL == {y: (E[y]["dec"], E[y]["lc"]) for y in YRS}, "stage led for good from, and lead changes, equal an independent recount (all 12 editions)")
ok(all(A[y][0] == gc[y][0][0] and A[y][5] == gc[y][1][0] and A[y][6] == gc[y][2][0] for y in YRS) and all(A[y][j] == st[y][-1][4 + j] for y in YRS for j in (1, 2, 3)), "awards agree with the data: podium = classification top three; green, polka-dot and white = holders after stage 21")
a = aw.set_index("year")
ok(all(same(RN[A[y][i]], a.loc[y, c]) for y in YRS for i, c in enumerate(("yellow", "green", "polka", "white", "combative", "pod2", "pod3"))), "awards equal the independently verified file data/raw/awards_v3.csv (7 names x 12 editions)")
ok(sorted(aw.year) == YRS and aw.apply(lambda r: r.pod2 != r.yellow and r.pod3 not in (r.yellow, r.pod2), axis=1).all(), "verified awards cover 2015-2026 with distinct podium names")
r16 = aw[aw.year == 2016].iloc[0]; ok((r16.yellow, r16.pod2, r16.pod3) == ("Chris Froome", "Romain Bardet", "Nairo Quintana"), "2016 podium corrected (Froome, Bardet, Quintana)")
# rider table: every number recomputed from the classifications and the stage table
ed = {}; rk = {}
for y in YRS:
    for k, (r, _, _) in enumerate(gc[y]): ed.setdefault(r, []).append(y); rk[(r, y)] = (k + 1, len(gc[y]))
okm = True; badm = []
for m in M:
    i, n, best, by, lv, lo, hi, *w = m; ys = ed.get(i, [])
    ranks = [rk[(i, y)][0] for y in ys]
    wins = [sum(1 for y in YRS for r in st[y] if r[2] == i and r[1] == t) for t in range(4)]; days = [sum(1 for y in YRS for r in st[y] if r[4 + j] == i) for j in range(4)]
    good = n == len(ys) >= 1 and best == min(ranks) and by in [y for y in ys if rk[(i, y)][0] == best] and 0 <= lo <= lv <= hi <= 100 and w == wins + days
    if not good: okm = False; badm.append(RN[i])
ok(okm and len({m[0] for m in M}) == len(M) == D["cov"]["riders"], f"rider table (n={len(M)}): Tours finished, best rank, stage wins by terrain and days in each jersey equal a recount from the classifications and the stage table {badm[:3]}")
obs = {}
for (r, y), (p, nn) in rk.items(): obs.setdefault(r, []).append(1 - (p - 1) / (nn - 1))
lm, par = BC.level_model(obs)
ok(all(m[4] == round(100 * lm[m[0]][0]) and m[5] == round(100 * lm[m[0]][1]) and m[6] == round(100 * lm[m[0]][2]) for m in M), "rider level and its interval equal an independent empirical-Bayes recomputation")
cm = D["cov"]["model"]
ok(abs(par["sw2"] - .0195) < .0015 and abs(par["mu"] - .451) < .002 and abs(par["tau2"] - .0631) < .0015 and cm == {k: round(v, 4) for k, v in par.items()}, f"level model parameters {({k: round(v, 4) for k, v in par.items()})} match the independent build (0.0195, 0.451, 0.063)")
wn_ = [m for m in M if sum(m[7:11]) > 0]; jr_ = [m for m in M if sum(m[11:15]) > 0]; t10_ = [m for m in M if m[2] <= 10]; any_ = {m[0] for m in wn_ + jr_ + t10_}
ok((len(M), len(wn_), len(jr_), len(t10_), len(any_), sum(1 for m in wn_ if sum(m[7:11]) == 1)) == (681, 103, 91, 62, 157, 58),
   f"rider types: only {len(any_)} of {len(M)} riders ({100 * len(any_) / len(M):.0f} %) have a stage win, a jersey day or a top-10 finish and {sum(1 for m in wn_ if sum(m[7:11]) == 1)} of {len(wn_)} winners have a single win, so no type labels are derived (the page states it)")
import level_model_check as LC
chk = LC.run({y: [r for r, _, _ in gc[y]] for y in YRS}); lo_ = chk["loeo"]; P_ = lo_["EB, percentile scale (dashboard)"]; Z_ = lo_["EB, normal-scores scale"]
fp_ = LC.fit(obs)
ok(max(abs(LC.post(fp_, i)[0] - lm[i][0]) for i in lm) < 1e-12 and abs(fp_["sw2"] - par["sw2"]) < 1e-12 and abs(fp_["tau2"] - par["tau2"]) < 1e-12, "level check tool: its estimator is the build's estimator (same posterior means and variance components)")
ok(P_["n"] == Z_["n"] == 1573 and P_["rmse"] < lo_["rider raw mean"]["rmse"] and lo_["global mean"]["rmse"] > 1.7 * P_["rmse"], f"level model, leave-one-edition-out (1,573 predictions): shrinkage beats the rider's raw mean (RMSE {P_['rmse']:.3f} vs {lo_['rider raw mean']['rmse']:.3f}) and far beats the field mean ({lo_['global mean']['rmse']:.3f})")
ok(abs(P_["rmse"] - Z_["rmse"]) < .003 and abs(P_["mae"] - Z_["mae"]) < .003 and all(abs(m_["coverage"] - .95) < .01 for m_ in (P_, Z_)) and chk["agree"]["top10"] == 7,
   f"level model: a normal-scores scale does not predict better (RMSE {Z_['rmse']:.3f} vs {P_['rmse']:.3f}; MAE {Z_['mae']:.3f} vs {P_['mae']:.3f}); both 95% predictive intervals cover {100 * P_['coverage']:.1f}% and {100 * Z_['coverage']:.1f}%; it would change 3 of the top 10, so the percentile scale stays")
ok(round(chk["spread_p"][1], 2) == 1.72 and round(chk["spread_z"][1], 2) == 1.26 and lo_["_clipped_intervals_percentile_scale"] == 917, f"level model: within-rider spread differs by {chk['spread_p'][1]:.2f}x across rider groups on the percentile scale ({chk['spread_z'][1]:.2f}x on normal scores); {lo_['_clipped_intervals_percentile_scale']} of 1,573 predictive intervals are cut at 0 or 100%, which the page states")
ok(D["cov"]["editions"] == 12 and D["cov"]["stages"] == 252 and D["cov"]["finishers"] == sum(len(gc[y]) for y in YRS) == 1832, "coverage counters: 12 editions, 252 stages, 1,832 finishers")
keys = [K.canonical_key(n, K.load_aliases(R / "data/raw/identity_aliases.csv")) for n in RN]; nk = {i: " ".join(sorted(keys[i].split())) for i in ed}
sim = []
for p, q in itertools.combinations(sorted(ed), 2):
    if set(ed[p]) & set(ed[q]): continue
    s = difflib.SequenceMatcher(None, nk[p], nk[q])
    if (s.real_quick_ratio() >= .9 and s.quick_ratio() >= .9 and s.ratio() >= .9) or sorted(nk[p].replace(" ", "")) == sorted(nk[q].replace(" ", "")): sim.append((RN[p], RN[q]))
ok(len(set(keys)) == len(RN) and not sim, f"identity audit: {len(RN)} distinct canonical names; no near-duplicate (>= 90 % similar or anagram) among riders with disjoint editions {sim[:3]}")
rep = [n for n in RN if any(a.lower() == b.lower() for a, b in zip(n.split(), n.split()[1:]))]
ok(not rep, f"display names: no word repeated in a row (letour.fr prints 'TOBIAS LUND LUND ANDRESEN') {rep[:3]}")
dn = list(csv.DictReader(open(R / "data/raw/display_names.csv", encoding="utf-8"))); chg = [r for r in dn if r["display"] != r["as_printed"]]; shr = [r for r in dn if r["short"]]
inv = {v: int(k) for k, v in D["AL"].items()}; one = {n: [i for i, x in enumerate(RN) if x == n] for n in set(RN)}
ok(len(set(RN)) == len(RN) and len(M) == sum(1 for m in M if m[1] >= 1) == 681, "display names: 685 riders have 685 different names; the 681 classified riders (at least one Tour finished) are all listed by the default filter")
ok(len(chg) == len(D["AL"]) == 88 and all(inv.get(r["as_printed"]) is not None and RN[inv[r["as_printed"]]] == r["display"] for r in chg), "display names: each of the 88 curated rows in data/raw/display_names.csv gives exactly the name shown, and data.js keeps the registered form as an alias (AL), so a search for either finds the rider")
ok(len(shr) == len(D["SH"]) == 11 and all(D["SH"].get(r["display"]) == r["short"] and len(one.get(r["display"], [])) == 1 for r in shr), "display names: the 11 surname labels (SH) belong to one rider each and equal the curated column 'short'")
pb = [i for i, a in D["AL"].items() if a.startswith("Pello Bilbao ")]
ok(len(pb) == 1 and RN[int(pb[0])] == "Pello Bilbao" and D["AL"][pb[0]] == "Pello Bilbao Lopez De Armentia", "display names: Pello Bilbao is shown as everybody knows him and is still found by his registered name")
import finder_stats as FS
fs = FS.stats()
ok(fs["teams"] == 31 and fs["riders"] == 681 and fs["mixed"][3][:2] == (446, 284) and fs["mixed"][4][:2] == (376, 75) and fs["mixed"][5][:2] == (280, 13) and fs["teams_one"] == (13, 17, 2) and fs["teams_five"] == (0, 0, 0) and fs["riders_one"] == (9, 11, 0) and fs["riders_five"] == (84, 99, 0) and fs["median_one"] == (29, 3, 4),
   f"finder (D-69): the numbers behind keeping one box for riders and teams reproduce: a split would save {fs['riders_five'][1]} letters over 681 riders and none for the 31 teams {fs['riders_five']}")
ok(all(set(r) == {"as_printed", "display", "short", "basis"} and r["basis"] in {"common name", "first name", "surname label", "hyphen", "order", "accent", "spelling"} and not re.search(r"[<>;]|https?:", " ".join(r.values())) for r in dn) and len({r["as_printed"] for r in dn}) == len(dn), "display names: the table has four columns, a stated basis for every row and no duplicate registered name")
dtxt = " ".join(f.read_text(encoding="utf-8") for f in (R / "data/derived").glob("*.csv"))
ok(not [r["as_printed"] for r in chg if r["as_printed"] in dtxt], "display names: the public extracts in data/derived use the same names as the dashboard")
badt = [x for x in D["TN"] if re.search(r"\b(Xrg|Cma|Cgm|Ktm|Rga|Postnl|Totalenergies|Bikeexchange|Easypost|Mclaren|Alula|Nexthash)\b|Lease A Bike", x)]
ok(not badt and len(D["TN"]) == len(set(D["TN"])) == 112, f"team strings: 112 distinct, acronyms and brand spellings intact after title-casing {badt[:3]}")
ok(D["NT"] == {"2019-19": "Stopped by hail and a landslide: no stage winner", "2026-9": "Shortened to 154.6 km (planned 185.5 km)", "2026-21": "Shortened to 88.7 km (planned 132.5 km); classification neutralised after the first Montmartre circuit"}
   and st[2026][8][9] == 154.6 and st[2026][20][9] == 88.7, "stage notes: the three irregular stages are annotated and the two shortened 2026 stages carry their actual length")
ltd = R / "data/raw/ltd/gc_2015_2026.csv"
if ltd.exists() and (R / "data/raw/ltd/stages_2015_2026.csv").exists():
    f0 = hashlib.sha256((R / "dashboard/data.js").read_bytes()).hexdigest(); quiet(BC.main); f1 = hashlib.sha256((R / "dashboard/data.js").read_bytes()).hexdigest()
    ok(f0 == f1, "reproducible build: rebuilding data.js from the raw tables gives a byte-identical file")
else: skip("reproducible build: the private tables data/raw/ltd/*.csv are absent")

# ---- 2. extracts (small attributed tables in data/derived) against independent sources
es = pd.read_csv(R / "data/derived/edition_stages.csv").fillna(""); eg = pd.read_csv(R / "data/derived/edition_gc.csv"); em = pd.read_csv(R / "data/derived/edition_meta.csv"); sk = pd.read_csv(R / "data/derived/stage_km.csv").fillna("")
ok(len(es) == 252 and not es.duplicated(["year", "stage"]).any() and all(sorted(x.stage) == list(range(1, 22)) for _, x in es.groupby("year")), "stage extract: 12 editions x 21 stages, no duplicates")
last = es[es.stage == 21].set_index("year")
ok(all(same(last.loc[y, c], a.loc[y, c]) for y in YRS for c in ("yellow", "green", "polka", "white")), "jerseys worn after the last stage equal the verified award winners (all 12 years)")
ok(all(same(n, e) for y in YRS for n, e in zip(eg[(eg.year == y) & (eg["rank"] <= 3)].sort_values("rank").rider, (a.loc[y, "yellow"], a.loc[y, "pod2"], a.loc[y, "pod3"]))), "classification top three equal the verified podiums (all 12 years)")
ok(all((eg[eg.year == y]["rank"].tolist() == list(range(1, 11))) and (eg[eg.year == y].gap_s.is_monotonic_increasing) and eg[eg.year == y].gap_s.iloc[0] == 0 for y in YRS), "classification extract: ranks 1-10, gaps non-decreasing from 0")
ok(em.year.tolist() == YRS and (em.stages == 21).all() and em.finishers.between(100, 200).all() and em.starters.between(150, 220).all() and (em.finishers < em.starters).all(), "edition extract: 12 editions, 21 stages, plausible starters and finishers")
ok(all((em.set_index("year").loc[y, ["starters", "finishers", "teams"]].tolist() == [E[y]["s"], E[y]["f"], E[y]["nt"]]) and abs(em.set_index("year").loc[y, "distance_km"] - E[y]["km"]) < .05 for y in YRS), "edition extract agrees with data.js (starters, finishers, teams, route length)")
ok(len(sk) == 252 and sk.km.between(5, 260).all() and all(abs(x.km.sum() - em.set_index("year").loc[int(y), "distance_km"]) < .05 for y, x in sk.groupby("year")), "stage lengths: 252 stages, sums equal the edition route lengths")
rel = (em.distance_km / em.planned_km - 1).abs(); ok(rel.max() < .03, f"route length (sum of stages) within 3 % of the planned total of letour.fr for every edition (largest gap {100 * rel.max():.1f} %)")
ib = pd.read_csv(R / "data/raw/open/infobox_distance.csv").set_index("year").distance_km; dd = (em.set_index("year").distance_km - ib).abs()
ok(len(ib) == 12 and dd.max() <= 4 and (dd <= .11).sum() >= 8, f"route length (sum of printed stage lengths) against the Wikipedia infobox totals of all 12 editions: {int((dd <= .11).sum())} equal within 0.1 km, the largest gap {dd.max():.1f} km (2022 and 2023: stage lengths printed rounded to 0.5 km)")
w = pd.read_csv(R / "data/raw/open/wikipedia_stages.csv"); m = es.merge(w, on=["year", "stage"], suffixes=("", "_w")); m = m[m.type != "TTT"]
miss = [(int(r.year), int(r.stage), r.winner, r.winner_w) for r in m.itertuples() if str(r.winner_w).lower() != "none" and not set(re.findall("[a-z]+", K.asc(r.winner_w))) <= tok(r.winner)]
ok(not miss, f"stage winners agree with the independent Wikipedia tables on {len(m)} individual stages {miss[:3]}")
ok(es[es.winner == ""][["year", "stage"]].values.tolist() == [[2019, 19]], "the only stage without a winner is 2019 stage 19")
ok(all(same(RN[r[2]], es[(es.year == y) & (es.stage == r[0])].winner.iloc[0]) for y in YRS for r in st[y] if r[2] >= 0), "winners in data.js equal the stage extract (identity resolution kept every winner)")
ok(all(same(RN[r[4]], es[(es.year == y) & (es.stage == r[0])].yellow.iloc[0]) for y in YRS for r in st[y]), "yellow jersey holders in data.js equal the stage extract (252 stages)")
z25 = next((Path(p) for p in (os.environ.get("TDF2025_ZIP"), R.parent / "00_originais_imutaveis/340fb324-tour-de-france-2025-dashboard-main.zip", "/mnt/user-data/uploads/tour-de-france-2025-dashboard-main.zip") if p and Path(p).exists()), None)
if z25:
    s = pd.read_csv(io.BytesIO(zipfile.ZipFile(z25).read("tour-de-france-2025-dashboard-main/data/processed/published_standings.csv")))
    top = {c: s[(s.classification == c) & (s["rank"] == 1)]["rider / team"].iloc[0] for c in ("Points", "Mountains", "Young rider")}; r25 = aw[aw.year == 2025].iloc[0]
    ok((top["Points"], top["Mountains"], top["Young rider"]) == (r25.green, r25.polka, r25.white), "2025 jerseys match the independent published_standings of the 2025 repository")
else: skip("2025 cross-check: set TDF2025_ZIP to the 2025 repository zip")

# ---- 3. terrain labels and calendar
sty = pd.read_csv(R / "data/derived/stage_types_final.csv"); ov = pd.read_csv(R / "data/raw/stage_types_override.csv")
ok(len(sty) == 252 and set(sty.final) <= {"flat", "hilly", "mountain", "itt", "ttt"} and sty.final.notna().all(), "252 stages, each with one terrain class")
ok(set(sty.status) <= {"agreed", "wikipedia only", "legacy only", "disputed", "override", "checked"}, "every label carries its provenance status")
ok(int((sty.status == "disputed").sum()) == 0 and len(ov) == int(sty.status.isin(["override", "checked"]).sum()) == 7 and int((sty.status == "override").sum()) == 2 and ov.reason.str.len().min() > 150, "no label is left in dispute: the seven labels that the sources dispute or that the organisers' counts contradict are settled in the decision table, each with its evidence (2 overrides, 5 checked)")
dec = sty.status.isin(["override", "checked"])
ok((sty.final == sty.wikipedia.where(sty.status.isin(["agreed", "wikipedia only", "disputed", "checked"]), sty.final)).all() and (sty[dec].final == sty[dec].override).all(), "precedence respected: documented decision > Wikipedia table > legacy")
oc = pd.read_csv(R / "data/raw/open/official_stage_counts.csv").set_index("year")
cnt = sty[~sty.final.isin(["itt", "ttt"])].groupby(["year", "final"]).size().unstack(fill_value=0)
diff = {int(y): (int(cnt.loc[y, "flat"] - r.flat), int(cnt.loc[y, "hilly"] - r.hilly), int(cnt.loc[y, "mountain"] - r.mountain)) for y, r in oc.iterrows()}
ok(diff == {2015: (0, 0, 0), 2017: (0, 0, 0), 2018: (0, 0, 0), 2019: (0, 0, 0)}, f"flat/hilly/mountain counts equal the organisers' counts quoted by Wikipedia in 2015, 2017, 2018 and 2019: {diff}")
tm = {"flat": 0, "hilly": 1, "mountain": 2, "itt": 3, "ttt": 4}; ok(all(tm[t] == r[1] for t, (y, s) in zip(sty.final, zip(sty.year, sty.stage)) for r in [st[int(y)][int(s) - 1]]), "data.js terrain classes equal data/derived/stage_types_final.csv")
cal = pd.read_csv(R / "data/derived/stage_calendar.csv"); exp = {2015: [9, 16], 2016: [9, 16], 2017: [9, 15], 2018: [9, 15], 2019: [10, 15], 2020: [9, 15], 2021: [9, 15], 2022: [9, 15], 2023: [9, 15], 2024: [9, 15], 2025: [10, 15], 2026: [9, 15]}
got = {int(y): [int(s) for s in x.stage[x.rest_after == 1]][-2:] for y, x in cal.groupby("year")}
ok(got == exp == {y: E[y]["rest"] for y in YRS}, "the last two rest days of every edition come from the stage dates (2022's early transfer day is ignored) and match data.js")
ok(all(pd.to_datetime(x.date).is_monotonic_increasing and pd.to_datetime(x.date).is_unique for _, x in cal.groupby("year")), "stage dates strictly increase within every edition")

# ---- 4. privacy, security and language
gi = (R / ".gitignore").read_text(encoding="utf-8").splitlines()
need = ["data/raw/tdf_2015_2019_stage_results.csv", "data/raw/2025_individual_results.csv", "data/raw/2025_riders.csv", "data/raw/extra/", "data/raw/ltd/", "data/processed/stage_results.csv", "archive/stage_level_v3/data/", "private/"]
ok(all(n in gi for n in need), "the raw per-stage tables, local imports, third-party tables and birth dates are git-ignored")
ok(all(sum(1 for _ in open(f, encoding="utf-8")) <= 400 for f in (R / "data/derived").glob("*.csv")), "everything in data/derived is a small aggregate (<= 400 lines)")
ok(not re.search(r"\b(19[5-9]\d|200[0-4])-\d\d-\d\d\b", txt) and not re.search(r"\b(nationality|birth|dob)\b", txt, re.I), "dashboard/data.js carries no birth dates or nationality")
pubs = [p for g in ("README.md", "CHANGELOG.md", "LICENSE", "docs/**/*.md", "src/*.py", "tools/*.py", "tests/*.py", "dashboard/*.html", "dashboard/*.js", "data/derived/*.csv", "data/raw/*.csv", "dist/*.html", "release/*.html") for p in R.glob(g) if p.is_file()]
tel = [p.relative_to(R).as_posix() for p in pubs if re.search(r"(?<![\d.,])(?:\+351[ .-]?)?9[1236]\d[ .-]?\d{3}[ .-]?\d{3}(?![\d.,])", p.read_text(encoding="utf-8", errors="ignore"))]
ok(not tel, f"privacy: no telephone number (Portuguese mobile pattern) in any of the {len(pubs)} public text files {tel[:3]}")
dtx = (R / "docs/DECISIONS.md").read_text(encoding="utf-8")
ok(all(f"| D-{n:02d} |" in dtx for n in range(1, 72)), "the decision register has every ID from D-01 to D-71, none missing")
btf = R / "private/banned_terms.txt"
if btf.exists():
    terms = [re.compile(l.strip(), re.I) for l in btf.read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    hits = [(q.relative_to(R).as_posix(), t.pattern) for q in pubs for t in terms if t.search(q.read_text(encoding="utf-8", errors="ignore"))]
    ok(not hits, f"working notes stay private: none of the {len(terms)} terms of private/banned_terms.txt appears in any of the {len(pubs)} public text files {hits[:3]}")
else: skip("private-notes check: private/banned_terms.txt is absent (public clone)")
dist = R / "dist/cycling-performance-explorer.html"
if dist.exists():
    h = dist.read_text(encoding="utf-8"); csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', h)
    hashes = re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", csp[1]) if csp else []; inl = [base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() for s in re.findall(r"<script>(.*?)</script>", h, re.S)]
    ok(bool(csp) and sorted(hashes) == sorted(inl) and len(inl) >= 3, f"CSP lists the SHA-256 of each of the {len(inl)} inline scripts, and no other")
    ok(bool(csp) and all(x in csp[1] for x in ("default-src 'none'", "connect-src 'none'", "form-action 'none'", "object-src 'none'", "font-src data:", "img-src data:")) and "unsafe-eval" not in csp[1], "CSP denies everything by default (no connections, forms, plug-ins or eval); fonts and images only as data URIs")
    ok(not re.search(r"""(?:src|href)=["']https?:|url\(\s*["']?https?:|@import|googleapis|cdnjs|gstatic""", h), "no external resource references in the standalone page")
    ok(len(re.findall(r"@font-face", h)) == 6 and all(re.search(r"src:url\(data:font/woff;base64,", x) for x in re.findall(r"@font-face\{[^}]*\}", h)), "six self-hosted font faces, all embedded as data URIs")
    ok(not re.search(r"\b(19[5-9]\d|200[0-4])-\d\d-\d\d\b", h), "no birth-date-like values in the page")
else: skip("static page checks: build dist/ with src/make_standalone.py")
ok(all((R / f).exists() for f in ("LICENSE", "docs/SECURITY.md", "dashboard/fonts/OFL-Barlow.txt", "dashboard/lib/d3.v7.min.js")), "licence texts and the vendored libraries are present")
own = Path(__file__).name; scan = [p for g in ("README.md", "CHANGELOG.md", "docs/*.md", "docs/research/*.md", "src/*.py", "tools/*.py", "tests/*.py", "dashboard/index.html") for p in R.glob(g) if p.name != own]
pt = re.compile(r"\b(não|são|está|estão|também|então|porque|você|dados|edição|edições|etapas?|ficheiros?|obrigado|gráficos?|camisola|vencedor)\b|ção\b|ções\b", re.I)
us = re.compile(r"\b(colors?|gray|centers?|centered|analy[sz]e[sd]?|behaviors?|neighbors?|favorite|license)\b")
bad = [(p.relative_to(R).as_posix(), m[0]) for p in scan for m in [pt.search(p.read_text(encoding="utf-8"))] if m]
badus = [(p.relative_to(R).as_posix(), m[0]) for p in scan if p.suffix == ".md" for m in [us.search(re.sub(r"https?://\S+", "", p.read_text(encoding="utf-8")))] if m]
ok(not bad, f"all project text is in English (no Portuguese words in {len(scan)} text files) {bad[:3]}")
ok(not badus, f"British spelling in the documentation (no 'color', 'center', 'analyze', 'behavior', 'license' as a noun...) {badus[:3]}")

# ---- 5. import kit and packaging (kit for the optional stage-level layer)
import ingest_letour as IL
try: quiet(IL.selftest); ok(True, "ingest kit: quarantine, time fallback, winner check, alias rules, idempotence (synthetic fixture)")
except AssertionError as e: ok(False, f"ingest kit selftest: {e}")
def wrapper():
    t = Path(tempfile.mkdtemp()); pk = t / "ltd/src/letourdataset"; pk.mkdir(parents=True); (pk / "__init__.py").write_text("")
    (pk / "scraper.py").write_text(textwrap.dedent('''
        import pandas as pd
        MAX_CONCURRENT_REQUESTS = 10
        class Scraper:
            def __init__(self, history_page="x"):
                self._links = ["/en/history/2026/a", "/en/history/2014/a", "/en/history/2015/a"]; self._ranking_types = {"Individual (Stage)": "ite", "Points (Stage)": "ipe"}
            async def run(self):
                ys = [int(l.split("/")[3]) for l in self._links]
                return (pd.DataFrame({"Year": ys, "Stages": 1.0}), pd.DataFrame({"Year": ys, "Rank": 1}),
                        pd.DataFrame([{"Year": y, "Stages": 1.0, "Ranking type": k, "Rank": 1} for y in ys for k in self._ranking_types]))
    '''))
    import ltd_fetch_since_2015 as W
    try: per = quiet(W.fetch, t / "ltd", 2015, t / "out", 2); S = sys.modules["letourdataset.scraper"]; o = pd.read_csv(t / "out/TDF_All_Rankings_History_2015plus.csv")
    finally: [sys.modules.pop(k, None) for k in ("letourdataset", "letourdataset.scraper")]; sys.path.remove(str(t / "ltd/src"))
    return list(per.index) == [2015, 2026] and o["Ranking type"].unique().tolist() == ["Individual (Stage)"] and S.MAX_CONCURRENT_REQUESTS == 2 \
        and len((t / "out/MANIFEST.txt").read_text().splitlines()) == 4 and not list((t / "out").glob("*.part"))
try: ok(wrapper(), "fetch wrapper (fake scraper, no network): editions >= 2015 only, one ranking type, throttled, manifest written")
except Exception as e: ok(False, f"fetch wrapper: {e!r}")
import package_release as PR
def packaging():
    t = Path(tempfile.mkdtemp()); r = t / "p"; (r / "data/raw/extra").mkdir(parents=True); (r / "data/derived").mkdir(parents=True); (r / "release").mkdir()
    (r / ".gitignore").write_text("__pycache__/\ndata/raw/extra/\ndata/raw/secret.csv\n"); [(r / p).write_text("x") for p in ("data/raw/extra/letour_2022.csv", "data/raw/secret.csv", "data/derived/a.csv", "release/old.zip", "keep.txt")]
    names = {}
    for pub in (False, True): zp, bad = quiet(PR.package, f"t{int(pub)}.zip", r, t / "out", pub); names[pub] = (bad, {n.split("/", 1)[1] for n in zipfile.ZipFile(zp).namelist()})
    return names[False][0] == names[True][0] == 0 and "data/raw/secret.csv" in names[False][1] and not (names[True][1] & {"data/raw/secret.csv", "data/raw/extra/letour_2022.csv"}) \
        and {"keep.txt", "data/derived/a.csv", "SHA256SUMS.txt", ".gitignore"} <= names[True][1] and "release/old.zip" not in names[False][1]
ok(packaging(), "packaging: checkpoint keeps private files, --public drops what .gitignore lists, manifest verifies after extraction")

# ---- 6. route map: town coordinates (the distance rule), the base map and its attribution
import csv, math
PL, PC = D["PL"], D["PC"]
def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))
pcsv = list(csv.DictReader(open(R / "data/raw/open/place_coordinates.csv", encoding="utf-8", newline=""))); byp = {r["place"]: r for r in pcsv}
ok(len(PC) == len(PL) and len(byp) == len(pcsv) == len(PL) and set(byp) == set(PL), f"place_coordinates.csv lists each of the {len(PL)} places of data.js exactly once, no more and no fewer")
ok(all(PC[i] == [round(float(byp[p]["lat"]), 2), round(float(byp[p]["lon"]), 2)] for i, p in enumerate(PL)), "data.js PC holds the CSV coordinates rounded to 0.01 degree (about 1 km), in the order of PL")
ok(all(41.0 <= la <= 56.0 and -5.0 <= lo <= 13.0 for la, lo in PC), "every town lies in the region of the Tour (41-56 N, 5 W-13 E): no swapped or mis-signed coordinate")
SRC = {"geonames", "wikipedia", "web", "hand"}; ng = [r for r in pcsv if r["source"] != "geonames"]
anch = lambda r: hav((float(r["lat"]), float(r["lon"])), (float(r["anchor_lat"]), float(r["anchor_lon"]))) <= float(r["max_km"])
ok({r["source"] for r in pcsv} <= SRC and all(r["reference"] for r in pcsv if r["source"] != "hand") and all(r["note"] for r in pcsv if r["source"] == "hand")
   and all(r["anchor"] and r["max_km"] and anch(r) for r in ng) and not any(r["anchor"] or r["max_km"] for r in pcsv if r["source"] == "geonames"),
   f"provenance: every row names its source; the {len(ng)} points that are not a GeoNames record (Wikipedia, web, by hand) lie within their stated distance of a GeoNames anchor")
ok(not [(y, r[0]) for y in YRS for r in st[y] if hav(PC[r[10]], PC[r[11]]) > r[9] + 3], "distance rule: on all 252 stages the straight line from start to finish is no longer than the stage (3 km allowed for rounding)")
LOOPS = [(2015, 19), (2015, 21), (2017, 18), (2018, 21), (2021, 1), (2021, 21), (2022, 9), (2022, 18), (2022, 21), (2026, 20)]
ok([(y, r[0]) for y in YRS for r in st[y] if r[10] != r[11] and hav(PC[r[10]], PC[r[11]]) < .12 * r[9]] == LOOPS, "only ten stages have a line under 12 % of their length: the documented mountain loops and Paris circuits (more would point to a wrong town)")
CIRC = [(2015, 1), (2017, 1), (2017, 20), (2018, 3), (2019, 1), (2019, 13), (2019, 16), (2020, 1), (2020, 2), (2022, 1), (2023, 1), (2024, 9), (2025, 1), (2025, 5), (2025, 11), (2026, 1)]
ok([(y, r[0]) for y in YRS for r in st[y] if r[10] == r[11]] == CIRC and sum(r[1] >= 3 for y in YRS for r in st[y] if r[10] == r[11]) == 8, "16 stages start and finish in the same town (eight time trials, eight road-race loops), drawn as a ring, not a line")
ok(max(hav(PC[a[11]], PC[b[10]]) for y in YRS for a, b in zip(st[y], st[y][1:])) <= 800, "transfers between one finish and the next start are at most 800 km (the longest are the flights before the Paris finish)")
GJ = (R / "dashboard/geo.js").read_text(encoding="utf-8").strip(); geo = json.loads(GJ[len("window.GEO="):].rstrip(";")); w0, s0, e0, n0 = geo["box"]
def ring(a):
    x, y, out = a[0], a[1], [(a[0] / 100, a[1] / 100)]
    for i in range(2, len(a), 2): x += a[i]; y += a[i + 1]; out.append((x / 100, y / 100))
    return out
RG = [(iso, ring(a)) for iso, rs in geo["c"] for a in rs]
ok(geo["box"] == [-11.0, 36.5, 21.0, 58.0] and len(geo["c"]) == 22 and "FRA" in {i for i, _ in geo["c"]} and all(len(a) % 2 == 0 and len(a) >= 6 for _, rs in geo["c"] for a in rs), "geo.js: base map of 22 countries as delta-encoded rings of at least three vertices, clip box 11 W-21 E, 36.5-58 N")
ok(all(w0 - .005 <= x <= e0 + .005 and s0 - .005 <= y <= n0 + .005 for _, r in RG for x, y in r), f"geo.js: all {sum(len(r) for _, r in RG)} vertices lie inside the clip box")
ok(len(geo["t"]) == 20 and len(geo["r"]) == 5 and all(s0 <= la <= n0 and w0 <= lo <= e0 for _, la, lo in geo["t"]) and all(c and all(s0 <= la <= n0 and w0 <= lo <= e0 for la, lo in c) for _, c in geo["r"]), "geo.js: 20 reference towns and 5 range labels (with candidate positions) inside the box")
ok(len(GJ.encode()) < 40_000 and "http" not in GJ, "geo.js stays under 40 KB and holds no URL")
HT = (R / "dashboard/index.html").read_text(encoding="utf-8")
ok(all(s in HT for s in ("GeoNames", "Natural Earth", "CC BY 4.0", "CC BY-SA 4.0")) and "geo.js" in HT, "attribution: the page names GeoNames, Natural Earth and Wikipedia with their licences")
DS = (R / "docs/DATA_SOURCES.md").read_text(encoding="utf-8"); shaf = lambda p: hashlib.sha256((R / p).read_bytes()).hexdigest()
ok(shaf("dashboard/geo.js") in DS and shaf("data/raw/open/place_coordinates.csv") in DS and all(x in DS for x in ("239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255", "b5d7880bc94a02842a7a4a77707435e119c5eec2f8073892231093924afbdf7d")), "docs/DATA_SOURCES.md records the SHA-256 of geo.js and of place_coordinates.csv as they are, and of the two public files they were built from")
IX = (R / "index.html").read_text(encoding="utf-8")
ok("refresh" in IX and "dist/cycling-performance-explorer.html" in IX and (R / "dist/cycling-performance-explorer.html").exists() and "<script" not in IX.lower() and "Content-Security-Policy" in IX and not re.search(r"https?://", IX), "GitHub Pages entry point: the root index.html redirects to the dashboard file, runs no script and loads nothing")

print(f"{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
