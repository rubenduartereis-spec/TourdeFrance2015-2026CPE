"""Turn LeTourDataSet stage rankings (generated LOCALLY, see docs/LOCAL_DATA_RUN.md) into data/raw/extra/letour_<year>.csv.

Input   TDF_All_Rankings_History*.csv with columns Year, Stages, Ranking type, Rank, Rider, Team and either TotalSeconds/GapSeconds or Times/Gap
Output  data/raw/extra/letour_<year>.csv       year,stage,name,rank,team,time_s   PRIVATE (raw third-party per-stage tables, git-ignored)
        data/derived/ingest_report.csv         one row per stage: counts, time source, issues, status   (aggregate, safe to publish)
        data/derived/identity_suggestions.csv  possible aliases; confirm by hand in data/raw/identity_aliases.csv (never merged automatically)

Every stage is validated before it is written. A stage is QUARANTINED (not written) when its structure is wrong: fewer than 100 classified
riders, ranks that are not 1..N, or blank rider names. Softer problems (unusable times, a winner that disagrees with Wikipedia, ranks that
disagree with another source for the same stage) leave the stage in but are listed in the report.
Personal, non-commercial use only: ASO's terms forbid automated extraction without authorisation, so raw tables never leave this machine.

Usage   python src/ingest_letour.py TDF_All_Rankings_History.csv [--years 2015-2026] [--root DIR]   |   python src/ingest_letour.py --selftest
"""
import argparse, re, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent)); import tdfkeys as K
ROOT = Path(__file__).resolve().parents[1]
MIN_N = 100                    # fewer classified riders than this cannot be a Tour stage (the model also requires N >= 100)
T_MIN, T_MAX = 300, 30000      # plausible winner's time in seconds (a 5 min short time trial ... 8 h 20 min)
REQUIRED = {"Year", "Stages", "Ranking type", "Rank", "Rider", "Team"}

def secs(s):
    """"04h 17' 16''" -> 15436; "+ 00h 00' 12''" -> 12; "-", "s.t." or blank -> NaN."""
    s = str(s); sec = re.search(r"(\d+)\s*''", s); mn = re.search(r"(\d+)\s*'", re.sub(r"\d+\s*''", "", s)); h = re.search(r"(\d+)\s*h", s)
    return (int(h[1]) * 3600 if h else 0) + (int(mn[1]) * 60 if mn else 0) + (int(sec[1]) if sec else 0) if (h or mn or sec) else np.nan

def show(n): s = re.sub(r"\s+", " ", str(n)).strip(); return s.title() if s.isupper() else s

def parse_years(spec):
    out = set()
    for part in str(spec).split(","):
        a, _, b = part.partition("-"); out |= set(range(int(a), int(b or a) + 1))
    return out

def usable(t):
    """Winner's time plausible, at most 5% missing, and (almost) non-decreasing along the ranking."""
    f = t[np.isfinite(t)]
    return len(f) >= .95 * len(t) and bool(np.isfinite(t[0])) and T_MIN <= t[0] <= T_MAX and (np.diff(f) < 0).mean() <= .01

def pick_times(x):
    """x = classified riders sorted by rank. Prefer absolute times; fall back to the winner's time + gap. Returns (array or None, source)."""
    tot, gap = x.tot.to_numpy(float), x.gap.to_numpy(float)
    for src, t in (("absolute", np.where(tot > 0, tot, np.nan)), ("winner + gap", tot[0] + np.nan_to_num(gap))):
        if usable(t): return t, src
    return None, "none"

def check_stage(y, s, x, wiki, other, kf):
    """x = rows of one stage; wiki = Wikipedia winner surname or None; other = (key, rk) frame from another source or None.
    Returns (clean classified rows or None when quarantined, report row)."""
    issues, hard = [], False; n0 = len(x); x = x.drop_duplicates("Rider"); rk = pd.to_numeric(x.Rank, errors="coerce")
    cl = x[rk.notna()].assign(rk=rk[rk.notna()].astype(int)).sort_values("rk"); n = len(cl); src = "none"
    if n0 > len(x): issues.append(f"{n0 - len(x)} duplicate rider rows dropped")
    if n < MIN_N: issues.append(f"only {n} classified riders (minimum {MIN_N})"); hard = True
    elif list(cl.rk) != list(range(1, n + 1)): issues.append("ranks are not 1..N"); hard = True
    if n and (cl.Rider.isna() | cl.Rider.astype(str).str.strip().eq("")).any(): issues.append("blank rider names"); hard = True
    if not hard:
        t, src = pick_times(cl); cl = cl.assign(time_s=t if t is not None else np.nan)
        if t is None: issues.append("times unusable (finish type cannot be derived)")
        elif src == "absolute":
            g = cl.gap.to_numpy(float); m = np.isfinite(g) & (g > 0)
            if m.sum() and (np.abs((t - t[0])[m] - g[m]) > 1).mean() > .05: issues.append("absolute times and gaps disagree for more than 5% of riders")
        if wiki is not None and not set(re.findall(r"[a-z]+", K.asc(wiki))) <= set(K.key(cl.Rider.iloc[0]).split()):
            issues.append(f"winner '{show(cl.Rider.iloc[0])}' differs from Wikipedia's '{wiki}'")   # independent source, individual stages only
        if other is not None:
            j = cl.assign(key=cl.Rider.map(kf)).merge(other, on="key", suffixes=("", "_old"))
            if len(j) >= .8 * min(n, len(other)) and (np.abs(j.rk - j.rk_old) < .5).mean() < .95: issues.append("ranks disagree with the other source for more than 5% of riders")
    rep = dict(year=y, stage=s, rows=n0, classified=n, time_source=src, status="quarantined" if hard else "warning" if issues else "ok", issues="; ".join(issues))
    return (None if hard else cl), rep

def alias_suggestions(new, old, al, rej):
    """Nested token sets that never occur in the same stage are *possible* aliases (the same rider under two spellings). Humans confirm."""
    W = {}
    for df in (old, new):
        for k, g in df.groupby("key"): W.setdefault(k, set()).update(zip(g.year.astype(int), g.stage.astype(int)))
    known, out = set(old.key), []
    for k in sorted(set(new.key) - known):
        a = set(k.split()); cs = [c for c in sorted(known) if min(len(a), len(c.split())) >= 2 and (a < set(c.split()) or set(c.split()) < a)
                                  and frozenset((k, c)) not in rej and W[k].isdisjoint(W[c])]
        out += [(k, c, "suggested", "token sets nested and never in the same stage" + (f"; ambiguous ({len(cs)} candidates)" if len(cs) > 1 else "")) for c in cs]
    return out

def convert(src, root=ROOT, years=range(2015, 2027)):
    r = pd.read_csv(src, low_memory=False)
    if REQUIRED - set(r.columns): raise SystemExit(f"missing columns {sorted(REQUIRED - set(r.columns))}: expected the output of LeTourDataSet's scripts/download_data.py")
    r = r[(r["Ranking type"] == "Individual (Stage)") & r.Year.isin(set(years)) & r.Stages.notna()].copy()
    half = int((r.Stages % 1 != 0).sum()); r = r[r.Stages % 1 == 0].copy(); r["stage"] = r.Stages.astype(int)
    r["tot"] = r["TotalSeconds"] if "TotalSeconds" in r else r["Times"].map(secs); r["gap"] = r["GapSeconds"] if "GapSeconds" in r else r["Gap"].map(secs)
    ap, wp, sp = root / "data/raw/identity_aliases.csv", root / "data/raw/open/wikipedia_stages.csv", root / "data/processed/stage_results.csv"
    al = K.load_aliases(ap) if ap.exists() else {}; kf = lambda n: K.canonical_key(n, al)
    rej = {frozenset(p) for p in pd.read_csv(ap).query("status == 'rejected'")[["alias_key", "canonical_key"]].itertuples(index=False)} if ap.exists() else set()
    wiki = {(int(a), int(b)): str(c) for a, b, c, t in pd.read_csv(wp)[["year", "stage", "winner", "type"]].itertuples(index=False) if t != "TTT"} if wp.exists() else {}
    old = pd.read_csv(sp, usecols=["year", "stage", "key", "rk"]) if sp.exists() else pd.DataFrame(columns=["year", "stage", "key", "rk"])
    oth = {(int(y), int(s)): g[["key", "rk"]] for (y, s), g in old.groupby(["year", "stage"])}
    clean, rep = [], []
    for (y, s), x in r.groupby(["Year", "stage"]):
        c, p = check_stage(int(y), int(s), x, wiki.get((int(y), int(s))), oth.get((int(y), int(s))), kf); rep.append(p)
        if c is not None: clean.append(c.assign(year=int(y), stage=int(s)))
    d = pd.concat(clean, ignore_index=True) if clean else pd.DataFrame(columns=["year", "stage", "Rider", "rk", "Team", "time_s"])
    out = pd.DataFrame({"year": d.year, "stage": d.stage, "name": d.Rider.map(show), "rank": d.rk, "team": d.Team.map(lambda t: re.sub(r"\s+", " ", str(t)).strip()), "time_s": d.time_s})
    ex, de = root / "data/raw/extra", root / "data/derived"; ex.mkdir(parents=True, exist_ok=True); de.mkdir(parents=True, exist_ok=True)
    for y in sorted(set(years)): (ex / f"letour_{y}.csv").unlink(missing_ok=True)                  # idempotent: no stale file survives a re-run
    for y, g in out.groupby("year"): g.sort_values(["stage", "rank"]).to_csv(ex / f"letour_{int(y)}.csv", index=False)
    report = pd.DataFrame(rep, columns=["year", "stage", "rows", "classified", "time_source", "status", "issues"]); report.to_csv(de / "ingest_report.csv", index=False)
    sug = alias_suggestions(d.assign(key=d.Rider.map(kf)), old, al, rej) if len(d) and len(old) else []
    pd.DataFrame(sug, columns=["alias_key", "canonical_key", "status", "reason"]).to_csv(de / "identity_suggestions.csv", index=False)
    if len(report):
        s = report.groupby("year").agg(stages=("stage", "size"), ok=("status", lambda v: int((v == "ok").sum())), warnings=("status", lambda v: int((v == "warning").sum())),
                                      quarantined=("status", lambda v: int((v == "quarantined").sum())), median_N=("classified", "median"), times_ok=("time_source", lambda v: int((v != "none").sum())))
        print(s.to_string())
    print(f"{len(out)} rows written for years {sorted(out.year.unique().tolist())}; skipped {half} non-integer stage rows; alias suggestions: {len(sug)}; see data/derived/ingest_report.csv")
    return out, report, sug

def selftest():
    """Synthetic fixture (NOT real data): exercises quarantine, time fallback, Wikipedia winner check, alias rules and idempotence."""
    t = Path(tempfile.mkdtemp()); [(t / p).mkdir(parents=True) for p in ("data/processed", "data/raw/open")]
    pd.DataFrame({"year": [2021, 2022, 2022], "stage": [1, 1, 1], "key": ["del isaac toro", "herrada jose", "other rider"], "rk": [3, 4, 5]}).to_csv(t / "data/processed/stage_results.csv", index=False)
    pd.DataFrame({"year": [2022, 2022, 2022], "stage": [1, 3, 4], "type": ["F", "H", "F"], "winner": ["Toro", "Zzz", "Nobody"]}).to_csv(t / "data/raw/open/wikipedia_stages.csv", index=False)
    pd.DataFrame({"alias_key": ["herrada jose"], "canonical_key": ["herrada jesus"], "status": ["rejected"], "reason": ["x"]}).to_csv(t / "data/raw/identity_aliases.csv", index=False)
    def stage(y, s, n, skip=None, gapstyle=False, first="ISAAC DEL TORO ROMERO", kind="Individual (Stage)"):
        rows = []
        for i in range(n):
            if i + 1 == skip: continue
            tot = 15000 + (i // 20) * 6; gap = (i // 20) * 6
            rows.append((y, float(s), kind, i + 1, first if i == 0 else f"RIDER {i} X" if i != 1 else "JOSE HERRADA LOPEZ", "TEAM X", tot if not gapstyle or i == 0 else gap, gap))
        return rows
    rows = stage(2022, 1, 120) + stage(2022, 2, 150, skip=7) + stage(2022, 3, 130, gapstyle=True, first="SOMEONE ELSE") + stage(2022, 4, 105, first="NOBODY") + stage(2022, 5, 60) \
        + stage(2022, 6, 120, kind="Points (Stage)") + stage(2014, 1, 120) + [(2022, 1.5, "Individual (Stage)", 1, "HALF STAGE", "T", 1, 0)]
    pd.DataFrame(rows, columns=["Year", "Stages", "Ranking type", "Rank", "Rider", "Team", "TotalSeconds", "GapSeconds"]).to_csv(t / "r.csv", index=False)
    out, rep, sug = convert(t / "r.csv", t); st = dict(zip(rep.stage, rep.status)); src = dict(zip(rep.stage, rep.time_source)); iss = dict(zip(rep.stage, rep.issues))
    assert sorted(rep.stage) == [1, 2, 3, 4, 5] and (rep.year == 2022).all(), rep                      # 2014, Points and half stages are ignored
    assert st == {1: "ok", 2: "quarantined", 3: "warning", 4: "ok", 5: "quarantined"}, st              # gap-style times, rank hole, winner mismatch, N < 100
    assert src[1] == "absolute" and src[3] == "winner + gap" and "Wikipedia" in iss[3] and "not 1..N" in iss[2] and "only 60" in iss[5], (src, iss)
    assert sorted(out.stage.unique()) == [1, 3, 4] and out.groupby("stage").size().to_dict() == {1: 120, 3: 130, 4: 105} and out.time_s.notna().all(), out.groupby("stage").size()
    assert out[(out.stage == 1) & (out["rank"] == 1)].name.iloc[0] == "Isaac Del Toro Romero" and out.time_s.max() == 15000 + 6 * 6
    assert sug == [("del isaac romero toro", "del isaac toro", "suggested", sug[0][3])], sug           # nested + disjoint stages; the rejected Herrada pair is not suggested
    again = convert(t / "r.csv", t)[0]; assert len(again) == len(out) and sorted(p.name for p in (t / "data/raw/extra").glob("*.csv")) == ["letour_2022.csv"]
    assert secs("04h 17' 16''") == 15436 and secs("+ 00h 00' 12''") == 12 and np.isnan(secs("-")) and parse_years("2020-2022,2026") == {2020, 2021, 2022, 2026}
    print("selftest OK (synthetic fixture, not real data)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("csv", nargs="?"); ap.add_argument("--years", default="2015-2026"); ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--selftest", action="store_true"); a = ap.parse_args()
    if a.selftest or not a.csv: selftest()
    else: convert(Path(a.csv), Path(a.root), parse_years(a.years))
