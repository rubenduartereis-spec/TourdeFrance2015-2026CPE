"""Project tests: no network, no pytest needed.   Run: python tests/run_tests.py
Groups: 1 data invariants | 2 edition layer | 3 terrain labels and calendar | 4 privacy and security | 5 import kit and packaging.
Tests that need private files (raw per-stage tables) are skipped, not failed, when those files are absent (for instance in a public clone)."""
import base64, contextlib, hashlib, io, os, re, sys, tempfile, textwrap, zipfile
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "src"), str(R / "tools")]; import tdfkeys as K
res = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); res.append(bool(c))
def skip(m): print("SKIP " + m)
def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a, **k)
tok = lambda n: set(K.key(n).split())
same = lambda a, b: bool(a) and bool(b) and (tok(a) <= tok(b) or tok(b) <= tok(a))     # 'Egan Bernal' vs 'Egan Bernal Gomez'
aw = pd.read_csv(R / "data/raw/awards_v3.csv").fillna("")
YRS = list(range(2015, 2027))

# ---- 1. data invariants (private stage-level table)
sr = R / "data/processed/stage_results.csv"
if sr.exists():
    d = pd.read_csv(sr); g = d.groupby(["year", "stage"])
    ok(not d.duplicated(["year", "stage", "key"]).any(), "no duplicate (year, stage, rider)")
    ok((g.size() == g.N.first()).all(), "N equals the number of classified rows per stage")
    ok(d.P.between(0, 1).all() and (g.P.mean() - .5).abs().max() < 1e-9, "P in [0,1] and mean P per stage = 0.5 (mid-rank identity)")
    keys = set(d.key); ok("majka rafal" in keys and "andersen kragh soren" in keys, "identity keys keep the letters o-slash and l-stroke (v2 bug fixed)")
    ok("guillaume martin" in keys and "guillaume guyonnet martin" not in keys and "cort magnus" in keys, "confirmed aliases merged (G. Martin, M. Cort)")
    ok((g.N.first() >= 100).all() and set(d.type) <= {"flat", "hilly", "mountain", "itt"}, "every modelled stage has N >= 100 and one of four terrain classes (TTT excluded)")
else: skip("data invariants: data/processed/stage_results.csv is private and absent (run src/build_v3.py)")
ok(sorted(aw.year) == YRS, "awards cover 2015-2026")
ok(aw.apply(lambda r: r.pod2 != r.yellow and r.pod3 not in (r.yellow, r.pod2), axis=1).all(), "podium names distinct")
r16 = aw[aw.year == 2016].iloc[0]; ok((r16.yellow, r16.pod2, r16.pod3) == ("Chris Froome", "Romain Bardet", "Nairo Quintana"), "2016 podium corrected (Froome, Bardet, Quintana)")
z25 = next((Path(p) for p in (os.environ.get("TDF2025_ZIP"), R.parent / "00_originais_imutaveis/340fb324-tour-de-france-2025-dashboard-main.zip", "/mnt/user-data/uploads/tour-de-france-2025-dashboard-main.zip") if p and Path(p).exists()), None)
if z25:
    s = pd.read_csv(io.BytesIO(zipfile.ZipFile(z25).read("tour-de-france-2025-dashboard-main/data/processed/published_standings.csv")))
    top = {c: s[(s.classification == c) & (s["rank"] == 1)]["rider / team"].iloc[0] for c in ("Points", "Mountains", "Young rider")}; r25 = aw[aw.year == 2025].iloc[0]
    ok((top["Points"], top["Mountains"], top["Young rider"]) == (r25.green, r25.polka, r25.white), "2025 jerseys match the independent published_standings of the 2025 repository")
else: skip("2025 cross-check: set TDF2025_ZIP to the 2025 repository zip")

# ---- 2. edition layer (small attributed extracts of letour.fr results via LeTourDataSet)
es = pd.read_csv(R / "data/derived/edition_stages.csv").fillna(""); gc = pd.read_csv(R / "data/derived/edition_gc.csv"); em = pd.read_csv(R / "data/derived/edition_meta.csv")
ok(len(es) == 252 and not es.duplicated(["year", "stage"]).any() and all(sorted(x.stage) == list(range(1, 22)) for _, x in es.groupby("year")), "edition layer: 12 editions x 21 stages, no duplicates")
last = es[es.stage == 21].set_index("year"); a = aw.set_index("year")
ok(all(same(last.loc[y, c], a.loc[y, c]) for y in YRS for c in ("yellow", "green", "polka", "white")), "jerseys worn after the last stage equal the verified award winners (all 12 years)")
ok(all(same(n, e) for y in YRS for n, e in zip(gc[(gc.year == y) & (gc["rank"] <= 3)].sort_values("rank").rider, (a.loc[y, "yellow"], a.loc[y, "pod2"], a.loc[y, "pod3"]))), "GC top three equal the verified podiums (all 12 years)")
ok(all((gc[gc.year == y]["rank"].tolist() == list(range(1, 11))) and (gc[gc.year == y].gap_s.is_monotonic_increasing) and gc[gc.year == y].gap_s.iloc[0] == 0 for y in YRS), "GC top ten: ranks 1-10, gaps non-decreasing from 0")
ok(em.year.tolist() == YRS and (em.stages == 21).all() and em.finishers.between(100, 200).all(), "edition meta: 12 editions, 21 stages, 100-200 finishers")
w = pd.read_csv(R / "data/raw/open/wikipedia_stages.csv"); m = es.merge(w, on=["year", "stage"], suffixes=("", "_w")); m = m[m.type != "TTT"]
miss = [(int(r.year), int(r.stage), r.winner, r.winner_w) for r in m.itertuples() if str(r.winner_w).lower() != "none" and not set(re.findall("[a-z]+", K.asc(r.winner_w))) <= tok(r.winner)]
ok(not miss, f"stage winners agree with the independent Wikipedia tables on {len(m)} individual stages {miss[:3]}")
ok(es[es.winner == ""][["year", "stage"]].values.tolist() == [[2019, 19]], "the only stage without a winner is 2019 stage 19 (stopped by hail and a landslide)")

# ---- 3. terrain labels and calendar
st = pd.read_csv(R / "data/derived/stage_types_final.csv"); ov = pd.read_csv(R / "data/raw/stage_types_override.csv")
ok(len(st) == 252 and set(st.final) <= {"flat", "hilly", "mountain", "itt", "ttt"} and st.final.notna().all(), "252 stages, each with one terrain class")
ok(set(st.status) <= {"agreed", "wikipedia only", "legacy only", "disputed", "override"}, "every label carries its provenance status")
ok(int(st.status.isin(["disputed", "override"]).sum()) == 6 and len(ov) == int((st.status == "override").sum()) == 1 and ov.reason.str.len().min() > 40, "six flagged labels; the one override is documented in the override table")
ok((st.final == st.wikipedia.where(st.status.isin(["agreed", "wikipedia only", "disputed"]), st.final)).all() and (st[st.status == "override"].final == st[st.status == "override"].override).all(), "precedence respected: documented override > Wikipedia table > legacy")
cal = pd.read_csv(R / "data/derived/stage_calendar.csv"); exp = {2015: [9, 16], 2016: [9, 16], 2017: [9, 15], 2018: [9, 15], 2019: [10, 15], 2020: [9, 15], 2021: [9, 15], 2022: [9, 15], 2023: [9, 15], 2024: [9, 15], 2025: [10, 15], 2026: [9, 15]}
got = {int(y): [int(s) for s in x.stage[x.rest_after == 1]][-2:] for y, x in cal.groupby("year")}
ok(got == exp, "the last two rest days of every edition come from the stage dates (2022's early transfer day is ignored)")
ok(all(pd.to_datetime(x.date).is_monotonic_increasing and pd.to_datetime(x.date).is_unique for _, x in cal.groupby("year")), "stage dates strictly increase within every edition")

# ---- 4. privacy and security
gi = (R / ".gitignore").read_text(encoding="utf-8").splitlines()
need = ["data/raw/tdf_2015_2019_stage_results.csv", "data/raw/2025_individual_results.csv", "data/raw/2025_riders.csv", "data/raw/extra/", "data/raw/ltd/", "data/processed/stage_results.csv", "private/"]
ok(all(n in gi for n in need), "the raw per-stage tables, local imports and birth dates are git-ignored")
ok(all(sum(1 for _ in open(f, encoding="utf-8")) <= 400 for f in (R / "data/derived").glob("*.csv")), "everything in data/derived is a small aggregate (<= 400 lines)")
dist = R / "dist/cycling-performance-explorer.html"; dj = R / "dashboard/data.js"
if dist.exists():
    h = dist.read_text(encoding="utf-8"); csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', h)
    hashes = re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", csp[1]) if csp else []; inl = [base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() for s in re.findall(r"<script>(.*?)</script>", h, re.S)]
    ok(bool(csp) and sorted(hashes) == sorted(inl) and len(inl) >= 3, f"CSP lists the SHA-256 of each of the {len(inl)} inline scripts, and no other")
    ok(bool(csp) and all(x in csp[1] for x in ("default-src 'none'", "connect-src 'none'", "form-action 'none'", "object-src 'none'")) and "unsafe-eval" not in csp[1], "CSP denies everything by default (no connections, forms, plug-ins or eval)")
    ok(not re.search(r"""(?:src|href)=["']https?:|url\(\s*["']?https?:|@import|googleapis|cdnjs""", h), "no external resource references in the standalone page")
    ok(not re.search(r"\b(19[5-9]\d|200[0-4])-\d\d-\d\d\b", h), "no birth-date-like values in the page")
else: skip("static page checks: build dist/ with src/make_standalone.py")
if dj.exists(): ok(not re.search(r"dob|birth", dj.read_text(encoding="utf-8"), re.I), "dashboard/data.js carries no birth-date fields")

# ---- 5. import kit and packaging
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

print(f"{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
