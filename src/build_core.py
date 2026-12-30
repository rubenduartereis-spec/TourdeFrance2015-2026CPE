"""Uniform core build -> dashboard/data.js

Owner rule (2026-12-10): a category of information is shown only if it exists for ALL editions and ALL riders shown.
Everything below exists for all 12 editions (2015-2026): the final classification of every finisher, the stage table (winner, jersey holders, towns),
terrain class, date, stage length and the awards. Stage-level percentiles, ages and nationalities exist for some editions only and are NOT part of this build.

Inputs : data/raw/ltd/gc_2015_2026.csv, data/raw/ltd/stages_2015_2026.csv   (private: letour.fr via LeTourDataSet)
         data/raw/awards_v3.csv, data/raw/identity_aliases.csv, data/raw/open/{wikipedia_stages,stage_notes,place_coordinates}.csv, data/raw/2025_stages.csv
         (regenerated on every run from open/legacy inputs: data/derived/stage_calendar.csv via stage_calendar.py, stage_types_final.csv via stage_types.py)
Inputs also: data/raw/display_names.csv (curated display names, D-43).
Outputs: dashboard/data.js; data/derived/edition_stages.csv, edition_gc.csv, edition_meta.csv, stage_km.csv (small attributed extracts)."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tdfkeys as K, tdfnames as N, stage_calendar as SC, stage_types as ST

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data" / "raw"; DER = ROOT / "data" / "derived"
YEARS = list(range(2015, 2027)); TYPES = ["flat", "hilly", "mountain", "itt", "ttt"]
# Cross-check targets from an independent build (bib blocks and jersey tables): (starters, finishers) and (stage led for good from, lead changes).
EXPECT_SF = {2015: (198, 160), 2016: (198, 174), 2017: (198, 167), 2018: (176, 145), 2019: (176, 155), 2020: (176, 146), 2021: (184, 141),
             2022: (176, 135), 2023: (176, 150), 2024: (176, 141), 2025: (184, 160), 2026: (184, 158)}
EXPECT_DL = {2015: (7, 4), 2016: (8, 3), 2017: (14, 3), 2018: (11, 3), 2019: (19, 4), 2020: (20, 4), 2021: (8, 2), 2022: (11, 3), 2023: (6, 2),
             2024: (4, 3), 2025: (12, 6), 2026: (6, 3)}
AL = K.load_aliases(RAW / "identity_aliases.csv")
canon = lambda n: K.canonical_key(n, AL)


def compat(a, b):
    """Token lists describe the same name when every token of the shorter one equals, or is a >= 3-letter prefix of, a token of the other,
    and they share one whole token of >= 4 letters (a surname): 'egan bernal' ~ 'egan bernal gomez', 'dan martin' ~ 'daniel martin'."""
    def inside(s, l): return all(any(x == y or (len(x) >= 3 and y.startswith(x)) for y in l) for x in s)
    return (inside(a, b) or inside(b, a)) and any(len(t) >= 4 for t in set(a) & set(b))     # symmetric: the shorter spelling may be either argument


def stage_km():
    """One length per stage for all 12 editions: Wikipedia stage tables (2015-2024, 2026) and the 2025 stage list (identical to Wikipedia's table)."""
    w = pd.read_csv(RAW / "open" / "wikipedia_stages.csv")[["year", "stage", "km"]]; b = pd.read_csv(RAW / "2025_stages.csv")
    d = pd.concat([w, pd.DataFrame({"year": 2025, "stage": b.stage, "km": b.length})], ignore_index=True).sort_values(["year", "stage"]).reset_index(drop=True)
    assert len(d) == 252 and d.km.between(5, 260).all() and not d.duplicated(["year", "stage"]).any(), "stage lengths incomplete"
    n = pd.read_csv(RAW / "open" / "stage_notes.csv")[["year", "stage", "note"]]
    d = d.merge(n, on=["year", "stage"], how="left").fillna({"note": ""}); d.to_csv(DER / "stage_km.csv", index=False); return d


def level_model(obs):
    """obs: rider -> list of finishing percentiles p = 1 - (rank-1)/(N-1). Empirical-Bayes (method of moments): the rider mean is shrunk towards the
    field mean by B = tau2 / (tau2 + sw2/n); the posterior sd is sqrt(B * sw2 / n)."""
    n = {r: len(v) for r, v in obs.items()}; yb = {r: float(np.mean(v)) for r, v in obs.items()}
    sw2 = sum(((np.array(v) - yb[r]) ** 2).sum() for r, v in obs.items() if n[r] > 1) / sum(n[r] - 1 for r in obs if n[r] > 1)
    mu = float(np.mean(list(yb.values()))); tau2 = max(1e-6, float(np.var(list(yb.values()), ddof=1)) - float(np.mean([sw2 / n[r] for r in obs])))
    out = {}
    for r in obs:
        B = tau2 / (tau2 + sw2 / n[r]); m = mu + B * (yb[r] - mu); sd = (B * sw2 / n[r]) ** .5
        out[r] = (m, max(0., m - 1.96 * sd), min(1., m + 1.96 * sd))
    return out, dict(sw2=sw2, mu=mu, tau2=tau2)


def main():
    gcf, stf = RAW / "ltd" / "gc_2015_2026.csv", RAW / "ltd" / "stages_2015_2026.csv"
    if not (gcf.exists() and stf.exists()): sys.exit("data/raw/ltd/*.csv are private and absent: keep the committed dashboard/data.js (see docs/LOCAL_DATA_RUN.md).")
    DER.mkdir(parents=True, exist_ok=True); SC.calendar(); ST.table().to_csv(DER / "stage_types_final.csv", index=False)
    km = stage_km(); cal = pd.read_csv(DER / "stage_calendar.csv"); ty = pd.read_csv(DER / "stage_types_final.csv"); aw = pd.read_csv(RAW / "awards_v3.csv").fillna("")
    g = pd.read_csv(gcf); g = g[pd.to_numeric(g.Rank, errors="coerce").notna()].copy(); g["rank"] = g.Rank.astype(int); g["year"] = g.Year.astype(int)
    g["key"] = g.Rider.map(canon); g = g.sort_values(["year", "rank"]).reset_index(drop=True)
    for y, x in g.groupby("year"):
        assert x["rank"].tolist() == list(range(1, len(x) + 1)) and x.GapSeconds.is_monotonic_increasing and x.GapSeconds.iloc[0] == 0, f"{y}: classification is not 1..N"
    assert not g.duplicated(["year", "key"]).any(), "a rider appears twice in one classification"

    # ---- identities: classification names are the backbone; every other name (winners, jerseys, awards) is resolved onto them
    ids, toks, yrs, var = {}, {}, defaultdict(set), defaultdict(Counter)
    for k in sorted(g.key.unique()): ids[k] = len(ids); toks[k] = k.split()
    for k, y in zip(g.key, g.year): yrs[k].add(y)
    for k, n in zip(g.key, g.Rider): var[ids[k]][N.show(n)] += 1
    merged, extra = [], []

    def rid(name, year=None):
        if name is None or (isinstance(name, float) and np.isnan(name)) or not str(name).strip(): return -1
        k = canon(name); n = N.show(name)
        if k not in ids:
            t = k.split(); c = [x for x in ids if compat(t, toks[x])]
            if len(c) > 1 and year: c = [x for x in c if year in yrs[x]] or c
            if len(c) == 1: merged.append((n, c[0])); k = c[0]
            else:
                if len(c) > 1: print("AMBIGUOUS name, kept separate:", n, c)
                ids[k] = len(ids); toks[k] = t; extra.append(n)
        var[ids[k]][n] += 1; return ids[k]

    # ---- stage table (letour.fr via LeTourDataSet): 2022 has junk duplicates and a transfer row that is not a stage
    s = pd.read_csv(stf); s = s[s.Start.fillna("").str.lower() != "transfert"].drop_duplicates(["Year", "Stages"], keep="first").copy()
    s["year"] = s.Year.astype(int); s["stage"] = s.Stages.astype(int)
    s = s.rename(columns={"Yellow Jersey": "yellow", "Green jersey": "green", "Polka-dot jersey": "polka", "White jersey": "white", "Start": "start", "End": "end"})
    wn = s["Winner of stage"].fillna("").str.extract(r"^\s*(.*?)\s*(?:\((.*)\))?\s*$"); s["wname"] = wn[0]; s["wteam"] = wn[1].fillna("")
    s = s.merge(ty[["year", "stage", "final"]], on=["year", "stage"]).merge(cal[["year", "stage", "date", "rest_after"]], on=["year", "stage"]) \
         .merge(km[["year", "stage", "km", "note"]], on=["year", "stage"]).sort_values(["year", "stage"]).reset_index(drop=True)
    assert len(s) == 252 and all(x.stage.tolist() == list(range(1, 22)) for _, x in s.groupby("year")) and s.final.isin(TYPES).all(), "stage table is not 12 x 21"

    tn = sorted(({N.pretty_team(t) for t in g.Team} | {N.pretty_team(t) for t in s.wteam if t} | {N.pretty_team(t) for t in s.wname[s.final == "ttt"]}) - {""})
    tix = {t: i for i, t in enumerate(tn)}; kn = sorted({N.project(t) for t in tn}); kix = {k: i for i, k in enumerate(kn)}; tp = [kix[N.project(t)] for t in tn]
    pl, pix = [], {}

    def plc(p):
        p = N.place(p)
        if p not in pix: pix[p] = len(pl); pl.append(p)
        return pix[p]

    E, A, obs, rep = {}, {}, defaultdict(list), {}
    wins = defaultdict(lambda: [0] * 4); days = defaultdict(lambda: [0] * 4)
    for y in YEARS:
        x = g[g.year == y]; n = len(x); gid = [ids[k] for k in x.key]; gteam = dict(zip(gid, x.Team.map(N.pretty_team)))
        bib = pd.to_numeric(x["Rider No."], errors="coerce").dropna().astype(int); blk = bib.groupby(bib // 10).apply(lambda v: int((v % 10).max()))
        per = int(blk.mode()[0]); starters = len(blk) * per
        for r_, i in enumerate(gid): obs[i].append((y, r_ + 1, 1 - r_ / (n - 1)))
        gc = [[i, tix[gteam[i]], int(t)] for i, t in zip(gid, x.GapSeconds)]
        tb = []                                                                     # one bib block = one team: [team, started, finished, best rank]
        for b, z in x.groupby(bib // 10):
            tb.append([tix[N.pretty_team(Counter(z.Team).most_common(1)[0][0])], per, len(z), int(z["rank"].min())])
        tb.sort(key=lambda r: r[3])
        st, ylw = [], []
        for r in s[s.year == y].itertuples(index=False):
            ttt = r.final == "ttt"; w = -1 if ttt or not r.wname else rid(r.wname, y)
            team = N.pretty_team(r.wname if ttt else r.wteam) if (ttt or r.wteam) else (gteam.get(w, "") if w >= 0 else "")
            h = [rid(v, y) for v in (r.yellow, r.green, r.polka, r.white)]; ylw.append(h[0]); t = TYPES.index(r.final)
            if w >= 0 and t < 4: wins[w][t] += 1
            for j, v in enumerate(h):
                if v >= 0: days[v][j] += 1
            st.append([int(r.stage), t, w, tix[team] if team else -1, *h, r.date, round(float(r.km), 1), plc(r.start), plc(r.end)])
        win = gid[0]; dec = next(i + 1 for i in range(21) if all(v == win for v in ylw[i:])); lc = sum(1 for a, b in zip(ylw, ylw[1:]) if a >= 0 and b >= 0 and a != b)
        rest = [int(v) for v in s[(s.year == y) & (s.rest_after == 1)].stage][-2:]
        E[y] = dict(km=round(float(s[s.year == y].km.sum()), 1), s=starters, f=n, nt=len(blk), per=per, wt=int(x.TotalSeconds.iloc[0]), dec=dec, lc=lc, rest=rest,
                    gd=[plc(s[(s.year == y) & (s.stage == 1)].start.iloc[0]), N.GRAND_DEPART_COUNTRY[y]], gc=gc, tb=tb, st=st)
        rep[y] = (starters, n, dec, lc)
        a = aw[aw.year == y].iloc[0]; A[y] = [rid(a[c], y) for c in ("yellow", "green", "polka", "white", "combative", "pod2", "pod3")]
        assert A[y][0] == gid[0] and A[y][5] == gid[1] and A[y][6] == gid[2], f"{y}: awards disagree with the final classification"

    R = [""] * len(ids)
    for i, c in var.items(): R[i] = min(c, key=lambda v: (len(v.split()), v.isascii(), -c[v], len(v), v))   # fewest tokens; keep diacritics (Pogačar) when spellings differ only by them
    # ---- display names (D-43): the name a rider is known by, from data/raw/display_names.csv; the registered form stays as a search alias (AL) and
    # `short` is the surname label for chips and stage winners where the generic rule would pick the wrong words (SH). Every row must match exactly one rider.
    dn = pd.read_csv(RAW / "display_names.csv", dtype=str, keep_default_na=False); at = {n: i for i, n in enumerate(R)}; AL, SH = {}, {}
    assert not dn.as_printed.duplicated().any() and len(at) == len(R), "display_names.csv: a name is listed twice, or two riders are registered under one name"
    for r in dn.itertuples():
        assert r.as_printed in at, f"display_names.csv: '{r.as_printed}' is not a rider name in the data"
        i = at[r.as_printed]
        if r.display != r.as_printed: AL[i] = r.as_printed; R[i] = r.display
        if r.short: SH[r.display] = r.short
    assert len({canon(n) for n in R}) == len(R), "two riders share one display name"
    # ---- rider table: riders with at least one finish
    lm, par = level_model({i: [p for _, _, p in v] for i, v in obs.items()}); M = []
    for i, v in sorted(obs.items(), key=lambda kv: R[kv[0]]):
        best = min(v, key=lambda t: (t[1], t[0])); m, lo, hi = lm[i]
        M.append([i, len(v), best[1], best[0], round(100 * m), round(100 * lo), round(100 * hi), *wins[i], *days[i]])

    # ---- extracts (small, attributed)
    nm = lambda i: R[i] if i >= 0 else ""
    es = [dict(year=y, stage=r[0], winner=(tn[r[3]] if r[1] == 4 and r[3] >= 0 else nm(r[2])), winner_team=(tn[r[3]] if r[1] != 4 and r[3] >= 0 else ""),
               yellow=nm(r[4]), green=nm(r[5]), polka=nm(r[6]), white=nm(r[7]), start=pl[r[10]], end=pl[r[11]]) for y in YEARS for r in E[y]["st"]]
    pd.DataFrame(es).to_csv(DER / "edition_stages.csv", index=False)
    pd.DataFrame([dict(year=y, rank=k + 1, rider=R[r[0]], team=tn[r[1]], gap_s=r[2]) for y in YEARS for k, r in enumerate(E[y]["gc"][:10])]).to_csv(DER / "edition_gc.csv", index=False)
    pd.DataFrame([dict(year=y, distance_km=E[y]["km"], planned_km=int(g[g.year == y]["Distance (km)"].iloc[0]), starters=E[y]["s"], finishers=E[y]["f"], teams=E[y]["nt"],
                       stages=len(E[y]["st"])) for y in YEARS]).to_csv(DER / "edition_meta.csv", index=False)

    # ---- place coordinates for the route map: one point per place name (provenance and checks in data/raw/open/SOURCES.md), rounded to 0.01 degrees (about 1 km)
    pc = pd.read_csv(RAW / "open" / "place_coordinates.csv", dtype=str, keep_default_na=False)
    assert not pc.place.duplicated().any() and set(pc.place) == set(pl), f"place coordinates do not match the {len(pl)} places: missing {sorted(set(pl) - set(pc.place))}, unused {sorted(set(pc.place) - set(pl))}"
    xy = {r.place: [round(float(r.lat), 2), round(float(r.lon), 2)] for r in pc.itertuples()}

    D = dict(y=YEARS, R=R, AL=AL, SH=SH, TN=tn, TP=tp, K=kn, PL=pl, PC=[xy[p] for p in pl], NT={f"{r.year}-{r.stage}": r.note for r in km.itertuples() if r.note}, E={str(y): E[y] for y in YEARS}, A={str(y): A[y] for y in YEARS}, M=M,
             cov=dict(editions=len(YEARS), stages=252, finishers=int(len(g)), riders=len(M), model={k: round(v, 4) for k, v in par.items()}))
    out = ROOT / "dashboard" / "data.js"; out.write_text("window.TDF=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    bad = {y: (rep[y][:2], EXPECT_SF[y]) for y in YEARS if rep[y][:2] != EXPECT_SF[y]}; bad2 = {y: (rep[y][2:], EXPECT_DL[y]) for y in YEARS if rep[y][2:] != EXPECT_DL[y]}
    print(f"data.js: {out.stat().st_size // 1024} KB | {len(R)} identities, {len(M)} with a finish | {len(tn)} team strings, {len(kn)} projects, {len(pl)} places")
    print("name variants merged:", sorted(set(merged))[:12], "| not in any classification:", sorted(set(extra)))
    print("level model:", {k: round(v, 4) for k, v in par.items()})
    print("starters/finishers vs cross-check:", "all 12 agree" if not bad else bad); print("led-for-good stage / lead changes vs cross-check:", "all 12 agree" if not bad2 else bad2)
    print("sum of stage lengths vs published planned totals (km):", {y: (E[y]["km"], int(g[g.year == y]["Distance (km)"].iloc[0])) for y in YEARS})


if __name__ == "__main__":
    main()
