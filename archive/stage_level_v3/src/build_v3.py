"""Build dashboard/data.js (v3) from the raw layers.

Layers
  stage-level rows : legacy sources (tdf package 2015-19, 2025 repository); LeTourDataSet extras (data/raw/extra/letour_<year>.csv,
                     produced by src/ingest_letour.py) are primary only for years the legacy sources do not cover, and supply
                     times for finish typing in every year.
  edition layer    : podium, jerseys, GC top 10, stage winners, jersey holders, terrain, dates and rest days for all editions.
Outputs: dashboard/data.js, data/processed/stage_results.csv (private), data/derived/edition_*.csv and stage_calendar.csv
(small attributed extracts)."""
import json, re, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tdfkeys as K, stage_types as ST

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data" / "raw"; DER = ROOT / "data" / "derived"
TYPES = ["flat", "hilly", "mountain", "itt"]
# One team 'project' = one licence/lineage across sponsor names. First match wins (order matters: 'giant' before 'alpecin').
# B&B Hotels was a separate licence until the 2024 merger with Arkea; Dimension Data / NTT / Qhubeka is one lineage.
RULES = [("katusha", "Katusha–Alpecin"), ("giant|sunweb|dsm|picnic", "Picnic PostNL"), ("alpecin", "Alpecin–Premier Tech"),
 ("jumbo|visma|lottonl", "Visma–Lease a Bike"), ("sky|ineos", "Ineos Grenadiers"), ("uae|lampre", "UAE Team Emirates"), ("quick", "Soudal Quick-Step"),
 ("bora|red bull", "Red Bull–BORA–hansgrohe"), ("trek|lidl", "Lidl–Trek"), ("bahrain", "Bahrain Victorious"), ("cannondale|garmin|ef education|ef pro", "EF Education–EasyPost"),
 ("orica|greenedge|mitchelton|bikeexchange|jayco", "Jayco AlUla"), ("fdj|groupama", "Groupama–FDJ"), ("ag2r|decathlon", "Decathlon CMA CGM"), ("astana", "XDS Astana"),
 ("israel|nsn", "NSN Cycling"), ("cofidis", "Cofidis"), ("bretagne|fortuneo|arkea|samsic", "Arkéa–B&B Hotels"), ("b&b|vital concept", "B&B Hotels"),
 ("direct energie|europcar|totalenergies", "TotalEnergies"), ("lotto", "Lotto"), ("wanty|gobert|intermarche", "Intermarché–Wanty"), ("uno-x", "Uno-X Mobility"),
 ("tudor", "Tudor Pro Cycling"), ("mtn|dimension|ntt|qhubeka", "Dimension Data / NTT / Qhubeka"), ("bmc|ccc", "BMC / CCC"), ("movistar", "Movistar"),
 ("tinkoff", "Tinkoff"), ("iam cycling", "IAM Cycling")]
EDH = ["s", "t", "w", "wt", "y", "g", "k", "wh", "f", "m", "kk", "dt"]   # columns of D.ed[year].st (declared once, rows are positional)

_AL = K.load_aliases(RAW / "identity_aliases.csv")
def asc(s): return K.asc(s)
def key(n): return K.canonical_key(n, _AL)                       # transliterates ø ł đ…; confirmed aliases merge name variants
def first_last(n): t = str(n).split(); return " ".join([t[-1]] + t[:-1])    # the tdf R package prints 'Surname Firstname'
def show(n): s = re.sub(r"\s+", " ", str(n)).strip(); return s.title() if s.isupper() else s
def project(team):
    t = re.sub(r"\s+", " ", asc(team)).strip(); return next((p for rx, p in RULES if re.search(rx, t)), str(team).strip())
def pretty_team(t):
    s = re.sub(r"\s+", " ", str(t)).strip(); s = s.title() if (s.isupper() or s.islower() or s.istitle()) else s
    return re.sub(r"\b(Uae|Bmc|Fdj|Ccc|Ntt|Iam|Ef|Dsm|Nsn|Mtn|Xds|Ag2R)\b", lambda m: m.group(1).upper(), s)

# ---------------------------------------------------------------------------------------------- stage-level rows
def load_legacy():
    a = pd.read_csv(RAW / "tdf_2015_2019_stage_results.csv"); a["stage"] = a.stage.str.replace("stage-", "").astype(int)
    a = a.assign(name=a.rider.map(first_last), time_s=np.nan)[["year", "stage", "name", "rank", "team", "age", "time_s"]]
    r = pd.read_csv(RAW / "2025_individual_results.csv").merge(pd.read_csv(RAW / "2025_stages.csv")[["day", "stage"]], on="day")
    r = r.merge(pd.read_csv(RAW / "2025_riders.csv")[["bib", "dob"]].rename(columns={"bib": "rider"}), on="rider", how="left")
    age = ((pd.Timestamp("2025-07-05") - pd.to_datetime(r.dob)).dt.days // 365.25)          # completed years at the Grand Départ; dob is dropped
    b = pd.DataFrame({"year": 2025, "stage": r.stage, "name": r["name"], "rank": r["rank"], "team": r.team, "age": age, "time_s": r.time})
    return pd.concat([a, b], ignore_index=True)

def load_extras():
    xs = sorted((RAW / "extra").glob("letour_*.csv"))
    return pd.concat([pd.read_csv(f) for f in xs], ignore_index=True) if xs else pd.DataFrame(columns=["year", "stage", "name", "rank", "team", "time_s"])

def fin(t):
    """Finish type from raw stage times: k = riders sharing the winner's time, m = gap to the next group (s).
    0 bunch sprint (k >= N/2) | 1 reduced sprint (6 <= k < N/2) | 3 solo (k = 1, m >= 5 s) | 2 break / small group (the rest)."""
    t = np.sort(np.asarray(t, float)); n = len(t); k = int((t == t[0]).sum()); m = float(t[k] - t[0]) if k < n else 0.0
    return [0 if k >= n / 2 else 1 if k >= 6 else 3 if (k == 1 and m >= 5) else 2, m, k]

def finish_types(tm, T):
    tm = tm.assign(rk=pd.to_numeric(tm["rank"], errors="coerce")).dropna(subset=["rk", "time_s"]); out = {}
    for (y, s), x in tm.groupby(["year", "stage"]):
        if T.get((int(y), int(s))) in TYPES[:3] and len(x) >= 100: out[(int(y), int(s))] = fin(x.time_s.to_numpy())
    return out

# ---------------------------------------------------------------------------------------------- calendar and rest days
def calendar():
    """Stage dates (Wikipedia stage tables; 2025 from its repository) and the two main rest days of each edition."""
    w = pd.read_csv(RAW / "open" / "wikipedia_stages.csv"); dm = w.date.str.split("-", expand=True).astype(int)
    c = pd.DataFrame({"year": w.year, "stage": w.stage, "date": pd.to_datetime(dict(year=w.year, month=dm[1], day=dm[0]))})
    b = pd.read_csv(RAW / "2025_stages.csv"); c = pd.concat([c, pd.DataFrame({"year": 2025, "stage": b.stage, "date": pd.to_datetime(b.day)})], ignore_index=True)
    c = c.sort_values(["year", "stage"]).reset_index(drop=True); c["gap"] = c.groupby("year").date.diff(-1).abs().dt.days
    rest = {int(y): [int(s) for s in x.stage[x.gap >= 2]] for y, x in c.groupby("year")}
    main = {y: (r[-2:] if len(r) >= 2 else [9, 15]) for y, r in rest.items()}                # the 2022 early transfer rest day is ignored
    c["rest_after"] = [int(s in rest[int(y)]) for y, s in zip(c.year, c.stage)]; DER.mkdir(parents=True, exist_ok=True)
    c.assign(date=c.date.dt.strftime("%Y-%m-%d"))[["year", "stage", "date", "rest_after"]].to_csv(DER / "stage_calendar.csv", index=False)
    return c, main

def block(y, s, rest): r = rest[y]; return 0 if s <= r[0] else 1 if s <= r[1] else 2

# ---------------------------------------------------------------------------------------------- edition layer
def edition_layer():
    """Small attributed extracts of the letour.fr results (via LeTourDataSet) for every edition. Raw files stay private; the extracts
    (top-10 classification, winners, jersey holders) are written to data/derived and used when the raw files are absent."""
    sf, gf = RAW / "ltd" / "stages_2015_2026.csv", RAW / "ltd" / "gc_2015_2026.csv"
    if sf.exists() and gf.exists():
        s = pd.read_csv(sf); s = s[s.Start.fillna("").str.lower() != "transfert"].drop_duplicates(["Year", "Stages"], keep="first")   # 2022 has junk duplicates
        wn = s["Winner of stage"].fillna("").str.extract(r"^\s*(.*?)\s*(?:\((.*)\))?\s*$")
        es = pd.DataFrame({"year": s.Year.astype(int), "stage": s.Stages.astype(int), "winner": wn[0].map(show), "winner_team": wn[1].fillna("").map(pretty_team),
                           "yellow": s["Yellow Jersey"].map(lambda v: show(v) if pd.notna(v) else ""), "green": s["Green jersey"].map(lambda v: show(v) if pd.notna(v) else ""),
                           "polka": s["Polka-dot jersey"].map(lambda v: show(v) if pd.notna(v) else ""), "white": s["White jersey"].map(lambda v: show(v) if pd.notna(v) else "")})
        g = pd.read_csv(gf); g = g[pd.to_numeric(g.Rank, errors="coerce").notna()].assign(Rank=lambda x: x.Rank.astype(int))
        eg = g[g.Rank <= 10].sort_values(["Year", "Rank"]).rename(columns={"Year": "year", "Rank": "rank", "GapSeconds": "gap_s"})
        eg = pd.DataFrame({"year": eg.year, "rank": eg["rank"], "rider": eg.Rider.map(show), "team": eg.Team.map(pretty_team), "gap_s": eg.gap_s})
        em = g.groupby("Year").agg(distance_km=("Distance (km)", "first"), finishers=("Rank", "size")).reset_index().rename(columns={"Year": "year"}); em["stages"] = em.year.map(es.groupby("year").size())   # LeTourDataSet counts 2022's transfer rows as stages
        es.to_csv(DER / "edition_stages.csv", index=False); eg.to_csv(DER / "edition_gc.csv", index=False); em.to_csv(DER / "edition_meta.csv", index=False)
    return pd.read_csv(DER / "edition_stages.csv").fillna(""), pd.read_csv(DER / "edition_gc.csv"), pd.read_csv(DER / "edition_meta.csv")

def make_namer(known):
    """Map any spelling of a rider onto the display name already used elsewhere (awards first, then stage-level riders)."""
    toks = {k: set(k.split()) for k in known}
    def f(n):
        if n is None or not str(n).strip(): return None
        n = re.sub(r"\s+", " ", str(n)).strip(); k = key(n)
        if k in known: return known[k]
        a = set(k.split()); m = [c for c, b in toks.items() if min(len(a), len(b)) >= 2 and (a < b or b < a)]
        return known[m[0]] if len(m) == 1 else n
    return f

# ---------------------------------------------------------------------------------------------- main
def main():
    DER.mkdir(parents=True, exist_ok=True); stt = ST.table(); stt.to_csv(DER / "stage_types_final.csv", index=False); T = {(int(y), int(s)): t for y, s, t in zip(stt.year, stt.stage, stt.final)}
    cal, rest = calendar(); leg = load_legacy(); ex = load_extras()
    d = pd.concat([leg, ex[~ex.year.isin(leg.year.unique())]], ignore_index=True)                  # one source per stage
    d["type"] = [T.get((int(y), int(s))) for y, s in zip(d.year, d.stage)]
    d["key"] = d.name.map(key); d["rk"] = pd.to_numeric(d["rank"], errors="coerce")
    d = d.drop_duplicates(["year", "stage", "key"], keep="last")
    print("stages without a terrain label (excluded):", d[d.type.isna()].groupby("year").stage.nunique().to_dict(), "| team time trials excluded:", d[d.type == "ttt"].groupby("year").stage.nunique().to_dict())
    d = d[d.type.isin(TYPES) & d.rk.notna()].copy()                                                # DNF/DNS/OTL/DSQ get no P, never 'last'
    g = d.groupby(["year", "stage"]).rk; d["N"] = g.transform("size"); d["rk"] = g.rank(method="average")
    d["P"] = 1 - (d.rk - 1) / (d.N - 1); assert d.P.between(0, 1).all() and (d.N >= 100).all()
    d["proj"] = d.team.map(project); d["age"] = d.age.fillna(0).astype(int)
    ks = sorted(d.key.unique()); ix = {k: i for i, k in enumerate(ks)}
    disp = d.sort_values("year", ascending=False).drop_duplicates("key").set_index("key").name
    projs = d.proj.value_counts().index.tolist(); pi = {p: i for i, p in enumerate(projs)}
    d = d.sort_values(["year", "stage", "rk"])
    rows = [[ix[k], int(y), TYPES.index(t), round(float(p), 3), int(round(r)), int(s), int(a), pi[pr]] for k, y, t, p, r, s, a, pr in zip(d.key, d.year, d.type, d.P, d.rk, d.stage, d.age, d.proj)]
    tm = pd.concat([ex.assign(src=0), leg[leg.time_s.notna()].assign(src=1)], ignore_index=True)
    tm = tm[tm.groupby(["year", "stage"]).src.transform("min") == tm.src]                           # prefer LeTourDataSet times when both exist
    F = finish_types(tm, T)
    A = pd.read_csv(RAW / "awards_v3.csv").fillna("")
    aw = {int(r.year): {"y": r.yellow, "g": r.green, "k": r.polka, "w": r.white, "c": r.combative, "pod": [n for n in (r.yellow, r.pod2, r.pod3) if n]} for r in A.itertuples()}
    P5 = pd.read_csv(RAW / "2025_riders.csv"); nat = {key(n): c for n, c in zip(P5.rider_name, P5.rider_country_code)}
    last = d.groupby("key").year.max(); alias = {p: sorted(set(map(str, x.team.dropna()))) for p, x in d.groupby("proj")}
    cov = {int(y): {"stages": int(x.stage.nunique()), "medianN": int(x.groupby("stage").N.first().median())} for y, x in d.groupby("year")}
    # ---- edition layer (all editions)
    es, eg, em = edition_layer()
    known = {key(n): n for a in aw.values() for n in [a["y"], a["g"], a["k"], a["w"], a["c"], *a["pod"]] if n}
    known.update({k: v for k, v in disp.items() if k not in known}); nm = make_namer(known)
    EN, EI = [], {}
    def ei(s):
        if s is None or s == "": return -1
        if s not in EI: EI[s] = len(EN); EN.append(s)
        return EI[s]
    ET = {}
    def et(s):                                                                                      # team strings: one spelling per key ('Lotto-Soudal' = 'LOTTO SOUDAL')
        if not s: return -1
        k = key(s)
        if k not in ET: ET[k] = ei(s)
        return ET[k]
    ESx = es.set_index(["year", "stage"]); years = sorted(aw); ed = {}; cd = cal.set_index(["year", "stage"]).date
    for y in years:
        st = []
        for s in sorted(n for (yy, n) in T if yy == y):
            t = T[(y, s)]; r = ESx.loc[(y, s)] if (y, s) in ESx.index else None; f = F.get((y, s), [-1, -1, -1]); dt = cd.get((y, s)); dt = f"{dt.day}-{dt.month}" if dt is not None else ""
            nn = lambda c: ei(nm(r[c])) if r is not None and r[c] != "" else -1
            w, wt = (et(pretty_team(r["winner"])) if r is not None and r["winner"] != "" else -1, -1) if t == "ttt" else (nn("winner"), et(r["winner_team"]) if r is not None else -1)   # a TTT winner is a team
            st.append([s, TYPES.index(t) if t in TYPES else 4 if t == "ttt" else -1, w, wt, nn("yellow"), nn("green"), nn("polka"), nn("white"), *f, dt])
        gc = [[ei(nm(a.rider)), et(a.team), int(a.gap_s)] for a in eg[eg.year == y].itertuples()]; m = em[em.year == y].iloc[0]
        ed[y] = {"st": st, "rest": rest[y], "gc": gc, "km": int(m.distance_km), "fin": int(m.finishers),
                 "dis": [int(s) for s in stt[(stt.year == y) & stt.status.isin(["disputed", "override"])].stage]}
    lay = {y: {"ranks": y in cov, "times": sum(1 for (yy, _) in F if yy == y) >= 10, "ages": bool(y in cov and (d[d.year == y].age > 0).mean() > .5)} for y in years}
    js = {"years": sorted(cov), "awYears": years, "types": TYPES, "riders": [disp[k] for k in ks], "rows": rows, "last": [int(last[k]) for k in ks],
          "nat": [nat.get(k, "") for k in ks], "natn": dict(zip(P5.rider_country_code, P5.rider_country_name)), "teams": projs, "tal": [alias[p] for p in projs],
          "aw": aw, "cov": cov, "lay": lay, "en": EN, "edh": EDH, "ed": ed}
    (ROOT / "dashboard/data.js").write_text("window.TDF=" + json.dumps(js, separators=(",", ":"), ensure_ascii=False) + ";", encoding="utf-8")
    d["week"] = [block(int(y), int(s), rest) for y, s in zip(d.year, d.stage)]
    d[["year", "stage", "type", "name", "key", "rk", "N", "P", "team", "proj", "age", "time_s", "week"]].to_csv(ROOT / "data/processed/stage_results.csv", index=False)
    print(pd.DataFrame(cov).T.to_string()); print(len(ks), "riders,", len(rows), "rows,", len(projs), "projects;", sum(1 for v in js["nat"] if v), "with nationality;", int((d.age > 0).mean() * 100), "% rows with age")
    print("edition layer:", {y: (len(ed[y]["st"]), len(ed[y]["gc"]), ed[y]["rest"]) for y in years}); print("names in table:", len(EN))
    miss = [n for a in aw.values() for n in [a["y"], a["g"], a["k"], a["w"], a["c"]] if n and key(n) not in ix]; print("award names without stage-level rows:", len(set(miss)))
    print("finish types (0 bunch,1 reduced,2 break,3 solo):", pd.Series([v[0] for v in F.values()]).value_counts().to_dict(), "| typed stages per year:", pd.Series([y for (y, _) in F]).value_counts().sort_index().to_dict())
    d["e"] = d.P - d.groupby(["key", "type"]).P.transform("mean")                                   # diagnostic: week 3 - week 1, terrain-adjusted, weeks = blocks between rest days
    q = d.groupby(["key", "week"]).e.agg(["mean", "var", "size"]).unstack("week"); q = q[(q[("size", 0)] >= 4) & (q[("size", 2)] >= 4)]
    dl = q[("mean", 2)] - q[("mean", 0)]; se2 = q[("var", 0)] / q[("size", 0)] + q[("var", 2)] / q[("size", 2)]; t2 = max(0, dl.var() - se2.mean())
    print(f"week 3 vs 1: {len(q)} riders, mean {dl.mean()*100:+.1f} pts, sd {dl.std()*100:.1f}, mean SE {np.sqrt(se2.mean())*100:.1f}, tau {np.sqrt(t2)*100:.1f}, reliability {t2/(t2+se2.mean()):.0%}")

if __name__ == "__main__": main()
