"""Empirical validation of the hierarchical model (`tdfmetrics`): writes `docs/validation/*.csv|json`.

Three tests, all with fixed seeds (reproducible):
  1. `sim`   — parameter recovery on simulated data with the SAME design (bias, coverage of the 95% CIs, calibration of the
               posterior of a_i/b_ik and of the probability p_best used to label profiles).
  2. `loeo`  — out-of-sample "leave-one-edition-out" prediction: fit without edition E and predict, for the riders who come
               back in it, the mean z per terrain in E. Compared with baselines and with the v2 method.
  3. `resid` — normality diagnostic of the residuals within cells (justifies the Blom-z + Gaussian choice).

Usage:  python3 -I src/validate_metrics.py [sim|loeo|forward|resid|all] [--nrep 24] [--jobs 2]
Output file names and column names (some Portuguese: `celulas` = cells, `resumo` = summary, `parametros` = parameters,
`residuos` = residuals) are kept from the original run; see docs/validation/README.md for a glossary.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tdfkeys as K  # noqa: E402
import tdfmetrics as M  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "docs" / "validation"


def load_stage_table() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "processed" / "stage_results.csv")
    al = K.load_aliases(ROOT / "data" / "raw" / "identity_aliases.csv")
    d["rider"] = d.name.map(lambda n: K.canonical_key(n, al))
    d["z"] = M.normal_score(d.rk, d.N)
    return d


# ---------------------------------------------------------------------------------------------------- 1. simulation
def _one_sim(args):
    seed, theta, mu, c = args
    rng = np.random.default_rng(seed)
    cs, truth = M.simulate_cells(c, theta, mu, rng)
    fit = M.fit_reml(cs)
    vc = M.variance_components(fit)
    riders, _, rel = M.posterior(cs, fit, n_draws=1000, seed=seed)
    R = len(c.riders)
    a_true = truth["a"]
    # true b per (rider, observed terrain) and the terrain where the rider stands out most
    ks_by_r = [np.unique(c.k[s:e]) for s, e in zip(c.starts, c.ends)]
    b_true = [np.array([truth["b"][(r, int(k))] for k in ks]) for r, ks in enumerate(ks_by_r)]
    best_true = [ks[np.argmax(b)] if len(ks) >= 2 else -1 for ks, b in zip(ks_by_r, b_true)]
    a_hat, a_sd = riders["a"].to_numpy(), riders["a_sd"].to_numpy()
    zscore_a = (a_hat - a_true) / a_sd
    # b: standardised error
    zb, eb, sdb = [], [], []
    for r, ks in enumerate(ks_by_r):
        for j, k in enumerate(ks):
            nm = M.TERRAINS[int(k)]
            zb.append((riders.loc[r, f"b_{nm}"] - b_true[r][j]) / riders.loc[r, f"b_sd_{nm}"])
            eb.append(riders.loc[r, f"b_{nm}"] - b_true[r][j]); sdb.append(riders.loc[r, f"b_sd_{nm}"])
    zb = np.array(zb)
    # p_best: for each rider with >=2 terrains, probability assigned to the terrain with the truly largest b
    pb_true, pb_hit, pb_max = [], [], []
    for r, ks in enumerate(ks_by_r):
        if len(ks) < 2:
            continue
        p = np.array([riders.loc[r, f"p_best_{M.TERRAINS[int(k)]}"] for k in ks])
        pb_true.append(p[list(ks).index(best_true[r])]); pb_max.append(p.max()); pb_hit.append(int(ks[np.argmax(p)] == best_true[r]))
    th = np.asarray(fit["theta"]); th0 = np.asarray(theta)
    cover = (vc["ic95_inf"].to_numpy() <= np.exp(th0)) & (np.exp(th0) <= vc["ic95_sup"].to_numpy())
    return {
        "seed": seed, "success": fit["success"], "log_err": (th - th0).tolist(), "cover": cover.tolist(),
        "corr_a": float(np.corrcoef(a_hat, a_true)[0, 1]), "rmse_a": float(np.sqrt(np.mean((a_hat - a_true) ** 2))),
        "sd_a_true": float(a_true.std()), "z_a_mean": float(zscore_a.mean()), "z_a_sd": float(zscore_a.std()),
        "z_b_mean": float(zb.mean()), "z_b_sd": float(zb.std()), "cover90_b": float((np.abs(zb) <= 1.645).mean()),
        "rel_a": float(rel["a"]), "rel_c": float(rel["c"]), "rel_b": float(rel["b"]),
        "pbest_hit": float(np.mean(pb_hit)), "pbest_mean_max": float(np.mean(pb_max)),
        "pbest_cal": [(float(lo), float(hi), int(m.sum()), float(np.mean(np.array(pb_hit)[m])) if m.any() else float("nan"))
                      for lo, hi in [(0, .4), (.4, .55), (.55, .7), (.7, .85), (.85, 1.01)]
                      for m in [(np.array(pb_max) >= lo) & (np.array(pb_max) < hi)]],
    }


def run_sim(d: pd.DataFrame, nrep: int, jobs: int):
    c = M.make_cells(d)
    fit = M.fit_reml(c)
    th, mu = fit["theta"], fit["mu"]
    jobsl = [(1000 + i, th, mu, c) for i in range(nrep)]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        res = list(ex.map(_one_sim, jobsl))
    names = [f"sigma2_{t}" for t in M.TERRAINS] + ["tau2_a", "tau2_c", "tau2_b"]
    le = np.array([r["log_err"] for r in res]); cv = np.array([r["cover"] for r in res], float)
    tab = pd.DataFrame({"parametro": names, "verdadeiro": np.exp(th), "vies_log_medio": le.mean(0), "dp_log": le.std(0, ddof=1),
                        "cobertura_IC95": cv.mean(0), "n_rep": len(res)})
    summ = {
        "n_rep": len(res), "convergiu": float(np.mean([r["success"] for r in res])),
        "corr_a_media": float(np.mean([r["corr_a"] for r in res])), "rmse_a_media": float(np.mean([r["rmse_a"] for r in res])),
        "sd_a_verdadeiro_medio": float(np.mean([r["sd_a_true"] for r in res])),
        "z_a_media": float(np.mean([r["z_a_mean"] for r in res])), "z_a_dp": float(np.mean([r["z_a_sd"] for r in res])),
        "z_b_media": float(np.mean([r["z_b_mean"] for r in res])), "z_b_dp": float(np.mean([r["z_b_sd"] for r in res])),
        "cobertura90_b": float(np.mean([r["cover90_b"] for r in res])),
        "fiabilidade_prevista": {k: float(np.mean([r[f"rel_{k}"] for r in res])) for k in "acb"},
        "pbest_acerto_terreno_top": float(np.mean([r["pbest_hit"] for r in res])),
        "pbest_max_medio": float(np.mean([r["pbest_mean_max"] for r in res])),
    }
    # calibration: per interval of maximum p_best, observed hit rate (aggregated over replicates)
    cal = {}
    for r in res:
        for lo, hi, n, h in r["pbest_cal"]:
            x = cal.setdefault((lo, hi), [0, 0.0]); x[0] += n; x[1] += (0 if np.isnan(h) else h) * n
    summ["calibracao_pbest"] = [{"intervalo": f"[{lo:.2f},{min(hi, 1):.2f})", "n": n, "taxa_acerto": (h / n if n else None)} for (lo, hi), (n, h) in sorted(cal.items())]
    OUT.mkdir(parents=True, exist_ok=True)
    tab.to_csv(OUT / "sim_parametros.csv", index=False); (OUT / "sim_resumo.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    print(tab.round(4).to_string(index=False)); print(json.dumps(summ, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------------------------------------------- 2. LOEO
def predict_methods(train: pd.DataFrame, test_cells: pd.DataFrame) -> pd.DataFrame:
    """Predictions for test cells (rider, type) using only `train`. Returns the DataFrame with the prediction columns."""
    c = M.make_cells(train); fit = M.fit_reml(c, ); riders, _, _ = M.posterior(c, fit, n_draws=200)
    mu = fit["mu"]; k = {t: i for i, t in enumerate(M.TERRAINS)}
    R = riders.set_index("rider")
    n, m, ss = M.terrain_summaries(c); ridx = {r: i for i, r in enumerate(c.riders)}
    d_v2, L_v2 = M.v2_specialisation(n, m, ss)          # v2 shrunk levels per rider×terrain (NaN if <2 riders or no data)
    out = test_cells.copy()
    mu_t = out.type.map(lambda t: mu[k[t]]).to_numpy()
    gm = np.array([train[train.type == t].z.mean() for t in M.TERRAINS])
    out["p_terrain_mean"] = out.type.map(lambda t: gm[k[t]]).to_numpy()
    def get(col_fn):
        v = np.full(len(out), np.nan)
        for i, (r, t) in enumerate(zip(out.rider, out.type)):
            if r in ridx:
                v[i] = col_fn(r, t)
        return v
    # raw means and v2 only exist if the rider has data in that terrain in training
    out["p_raw"] = get(lambda r, t: m[ridx[r], k[t]])
    out["p_v2"] = get(lambda r, t: L_v2[ridx[r], k[t]])
    out["p_reml_a"] = get(lambda r, t: mu[k[t]] + R.at[r, "a"])
    def full(r, t):
        b = R.at[r, f"b_{t}"]
        return mu[k[t]] + R.at[r, "a"] + (0.0 if np.isnan(b) else b)
    out["p_reml"] = get(full)
    out["seen_terrain"] = get(lambda r, t: float(n[ridx[r], k[t]] > 0))
    out["in_train"] = [r in ridx for r in out.rider]
    out["sigma2"] = [np.exp(fit["theta"][k[t]]) for t in out.type]
    return out


def run_loeo(d: pd.DataFrame, scheme: str = "loeo"):
    """scheme='loeo': training = all other editions; scheme='forward': training = earlier editions only (predicting the future)."""
    rows = []
    for E in sorted(d.year.unique()):
        tr, te = (d[d.year != E], d[d.year == E]) if scheme == "loeo" else (d[d.year < E], d[d.year == E])
        if scheme == "forward" and tr.year.nunique() < 2:
            continue
        tc = te.groupby(["rider", "type"]).agg(n=("z", "size"), ybar=("z", "mean")).reset_index()
        pr = predict_methods(tr, tc); pr["edition"] = E; rows.append(pr)
        print("edition", E, "test cells", len(tc), "with rider in training", int(pr.in_train.sum()), flush=True)
    allp = pd.concat(rows, ignore_index=True); OUT.mkdir(parents=True, exist_ok=True); allp.to_csv(OUT / f"{scheme}_celulas.csv", index=False)
    return summarise_loeo(allp, scheme)


def summarise_loeo(allp: pd.DataFrame, scheme: str = "loeo"):
    methods = {"terreno (sem informação do ciclista)": "p_terrain_mean", "média bruta ciclista×terreno": "p_raw", "v2 (encolhimento por momentos)": "p_v2",
               "REML só capacidade geral a": "p_reml_a", "REML a + b (modelo v3)": "p_reml"}
    res = []
    base = allp[allp.in_train & (allp.seen_terrain == 1)].dropna(subset=["p_raw", "p_v2", "p_reml", "p_reml_a"])   # set common to all methods
    sub = {"células comuns (ciclista viu o terreno no treino)": base,
           "ciclista no treino mas terreno novo": allp[allp.in_train & (allp.seen_terrain == 0)].dropna(subset=["p_reml", "p_reml_a"])}
    for gname, g in sub.items():
        if len(g) == 0:
            continue
        w = g.n.to_numpy(); y = g.ybar.to_numpy()
        for nm, col in methods.items():
            if col in ("p_raw", "p_v2") and g[col].isna().all():
                continue
            p = g[col].to_numpy(); ok = ~np.isnan(p)
            if ok.sum() == 0:
                continue
            wmse = np.sum(w[ok] * (y[ok] - p[ok]) ** 2) / w[ok].sum()
            b0 = np.sum(w[ok] * (y[ok] - g["p_terrain_mean"].to_numpy()[ok]) ** 2) / w[ok].sum()
            rho_s = stats.spearmanr(p[ok], y[ok])[0]
            # bootstrap CI by rider (resampling riders) for the difference against v2
            res.append({"conjunto": gname, "metodo": nm, "n_celulas": int(ok.sum()), "wMSE": wmse, "skill_vs_terreno": 1 - wmse / b0,
                        "spearman": rho_s, "pearson": float(np.corrcoef(p[ok], y[ok])[0, 1])})
    tab = pd.DataFrame(res); tab.to_csv(OUT / f"{scheme}_resumo.csv", index=False); print(tab.round(4).to_string(index=False))
    # bootstrap (by rider) of the wMSE difference REML-v2 and REML-raw, on the common set
    g = base.copy(); riders = g.rider.unique(); rng = np.random.default_rng(7); diffs = {"v2": [], "raw": [], "a_only": []}
    byr = {r: x for r, x in g.groupby("rider")}
    for _ in range(1000):
        pick = rng.choice(riders, len(riders)); x = pd.concat([byr[r] for r in pick]); w = x.n.to_numpy(); y = x.ybar.to_numpy()
        e = lambda col: np.sum(w * (y - x[col].to_numpy()) ** 2) / w.sum()
        diffs["v2"].append(e("p_v2") - e("p_reml")); diffs["raw"].append(e("p_raw") - e("p_reml")); diffs["a_only"].append(e("p_reml_a") - e("p_reml"))
    boot = {k: {"media": float(np.mean(v)), "ic95": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]} for k, v in diffs.items()}
    (OUT / f"{scheme}_bootstrap.json").write_text(json.dumps({"diferenca_wMSE (outro - REML a+b); positivo = REML melhor": boot}, indent=1, ensure_ascii=False))
    print(json.dumps(boot, indent=1, ensure_ascii=False))
    return tab


# ---------------------------------------------------------------------------------------------------- 3. residuals
def run_resid(d: pd.DataFrame):
    g = d.groupby(["rider", "year", "type"]).z
    n = g.transform("size"); mean = g.transform("mean"); x = d[n >= 3].copy()
    x["e"] = (x.z - mean[n >= 3]) * np.sqrt(n[n >= 3] / (n[n >= 3] - 1))        # residual corrected for the bias of the sample mean
    rows = []
    for t, y in list(x.groupby("type").e) + [("todos", x.e)]:
        y = y.to_numpy(); q = np.percentile(y, [1, 5, 25, 50, 75, 95, 99]) / y.std()
        qn = stats.norm.ppf([.01, .05, .25, .5, .75, .95, .99])
        rows.append({"terreno": t, "n": len(y), "dp": y.std(), "assimetria": stats.skew(y), "curtose_excesso": stats.kurtosis(y),
                     "max_desvio_quantis_vs_normal": float(np.abs(q - qn).max())})
    tab = pd.DataFrame(rows); OUT.mkdir(parents=True, exist_ok=True); tab.to_csv(OUT / "residuos.csv", index=False); print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", nargs="?", default="all", choices=["sim", "loeo", "forward", "resid", "all"])
    ap.add_argument("--nrep", type=int, default=24); ap.add_argument("--jobs", type=int, default=2); a = ap.parse_args()
    D = load_stage_table()
    if a.what in ("resid", "all"): run_resid(D)
    if a.what in ("loeo", "all"): run_loeo(D, "loeo")
    if a.what in ("forward", "all"): run_loeo(D, "forward")
    if a.what in ("sim", "all"): run_sim(D, a.nrep, a.jobs)
