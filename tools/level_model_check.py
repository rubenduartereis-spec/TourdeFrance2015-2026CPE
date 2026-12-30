"""Out-of-sample check of the rider level model. It is an analysis tool, not part of the build.

Question: is the dashboard's level (empirical Bayes on the finishing percentile p = 1 - (rank - 1)/(N - 1)) predicting
a rider's next result at least as well as the obvious alternatives, and does a normal-scores (probit) scale improve it?

Design, leave-one-edition-out: each edition is held out in turn, the model is estimated on the other eleven, and every rider who also
finished the held-out edition is predicted. Errors are always measured on the percentile scale, whatever scale the model works on.
Scales:  p = 1 - (rank - 1)/(N - 1)   (the dashboard)      z = inverse normal CDF of 1 - (rank - 0.5)/N   (normal scores)
Methods: global mean | rider's raw mean | empirical Bayes (method of moments, same estimator as build_core.level_model).

Run:  python tools/level_model_check.py        (reads dashboard/data.js; no network)"""
import json, math, statistics as st
from collections import defaultdict
from pathlib import Path
import numpy as np

ND = st.NormalDist()
R = Path(__file__).resolve().parents[1]


def observations(gc):
    """gc: {year: [rider ids in final-classification order]} -> list of (rider, year, p, z)."""
    out = []
    for y in sorted(gc):
        n = len(gc[y])
        for r, i in enumerate(gc[y], 1):
            out.append((i, y, 1 - (r - 1) / (n - 1), ND.inv_cdf(1 - (r - .5) / n)))
    return out


def fit(data):
    """Method-of-moments empirical Bayes for rider -> list of values (identical to build_core.level_model)."""
    n = {r: len(v) for r, v in data.items()}; yb = {r: float(np.mean(v)) for r, v in data.items()}
    multi = [r for r in data if n[r] > 1]
    sw2 = sum(((np.array(data[r]) - yb[r]) ** 2).sum() for r in multi) / sum(n[r] - 1 for r in multi)
    mu = float(np.mean(list(yb.values())))
    tau2 = max(1e-6, float(np.var(list(yb.values()), ddof=1)) - float(np.mean([sw2 / n[r] for r in data])))
    return dict(n=n, yb=yb, sw2=sw2, mu=mu, tau2=tau2)


def post(f, r):
    B = f["tau2"] / (f["tau2"] + f["sw2"] / f["n"][r])
    return f["mu"] + B * (f["yb"][r] - f["mu"]), (B * f["sw2"] / f["n"][r]) ** .5


def spread_by_quintile(obs, col):
    """Within-rider standard deviation in five groups of riders with at least three Tours, ordered by their mean (a check of constant variance)."""
    d = defaultdict(list)
    for o in obs: d[o[0]].append(o[col])
    rs = sorted((float(np.mean(v)), float(np.std(v, ddof=1))) for v in d.values() if len(v) >= 3); k = len(rs) // 5
    sds = [math.sqrt(np.mean([s * s for _, s in rs[i * k:(i + 1) * k]])) for i in range(5)]
    return sds, max(sds) / min(sds), len(rs)


def leave_one_edition_out(obs):
    """Prediction errors on the percentile scale for the four predictors; coverage and width of the 95% predictive interval for the two EB models."""
    yrs = sorted({o[1] for o in obs}); acc = defaultdict(lambda: defaultdict(list)); clipped = 0
    for y in yrs:
        tr = {c: defaultdict(list) for c in (2, 3)}; te = []
        for o in obs:
            if o[1] == y: te.append(o)
            else:
                for c in (2, 3): tr[c][o[0]].append(o[c])
        fp, fz = fit(tr[2]), fit(tr[3]); g = float(np.mean([o[2] for o in obs if o[1] != y]))
        for o in te:
            if o[0] not in tr[2]: continue
            truth = o[2]
            acc["global mean"]["e"].append(truth - g)
            acc["rider raw mean"]["e"].append(truth - fp["yb"][o[0]])
            m, sd = post(fp, o[0]); h = 1.96 * math.sqrt(sd ** 2 + fp["sw2"]); lo, hi = m - h, m + h; clipped += (lo < 0 or hi > 1)
            lo, hi, mp = max(0., lo), min(1., hi), min(1., max(0., m))
            acc["EB, percentile scale (dashboard)"]["e"].append(truth - mp); acc["EB, percentile scale (dashboard)"]["c"].append(lo <= truth <= hi); acc["EB, percentile scale (dashboard)"]["w"].append(hi - lo)
            m, sd = post(fz, o[0]); h = 1.96 * math.sqrt(sd ** 2 + fz["sw2"])
            acc["EB, normal-scores scale"]["e"].append(truth - ND.cdf(m)); acc["EB, normal-scores scale"]["c"].append(ND.cdf(m - h) <= truth <= ND.cdf(m + h)); acc["EB, normal-scores scale"]["w"].append(ND.cdf(m + h) - ND.cdf(m - h))
    out = {}
    for k, v in acc.items():
        e = np.array(v["e"]); out[k] = dict(n=len(e), rmse=float(math.sqrt((e ** 2).mean())), mae=float(np.abs(e).mean()),
                                            coverage=float(np.mean(v["c"])) if v["c"] else None, width=float(np.mean(v["w"])) if v["w"] else None)
    out["_clipped_intervals_percentile_scale"] = clipped
    return out


def order_agreement(obs):
    """How much the two scales disagree about who is at the top (all data)."""
    dp, dz = defaultdict(list), defaultdict(list)
    for o in obs: dp[o[0]].append(o[2]); dz[o[0]].append(o[3])
    fp, fz = fit(dp), fit(dz); ids = sorted(dp)
    mp = np.array([post(fp, i)[0] for i in ids]); mz = np.array([post(fz, i)[0] for i in ids])
    rank = lambda a: np.argsort(np.argsort(-a))
    rp, rz = rank(mp), rank(mz); top = lambda r, k: set(np.array(ids)[np.argsort(r)[:k]])
    return dict(spearman=float(np.corrcoef(rp, rz)[0, 1]), top10=len(top(rp, 10) & top(rz, 10)), top20=len(top(rp, 20) & top(rz, 20)), top50=len(top(rp, 50) & top(rz, 50)),
                moved_over_10=int((np.abs(rp - rz) > 10).sum()), riders=len(ids), params_p={k: fp[k] for k in ("sw2", "mu", "tau2")}, params_z={k: fz[k] for k in ("sw2", "mu", "tau2")})


def run(gc):
    obs = observations(gc)
    return dict(loeo=leave_one_edition_out(obs), spread_p=spread_by_quintile(obs, 2), spread_z=spread_by_quintile(obs, 3), agree=order_agreement(obs), n=len(obs))


if __name__ == "__main__":
    txt = (R / "dashboard/data.js").read_text(encoding="utf-8").strip(); D = json.loads(txt[len("window.TDF="):].rstrip(";"))
    r = run({int(y): [x[0] for x in D["E"][y]["gc"]] for y in D["E"]})
    print(f"{r['n']} results, leave-one-edition-out, errors on the percentile scale (0-1)")
    for k, v in r["loeo"].items():
        if k.startswith("_"): continue
        cov = f"  95% interval: coverage {100 * v['coverage']:.1f}%, mean width {v['width']:.3f}" if v["coverage"] is not None else ""
        print(f"  {k:36s} n={v['n']}  RMSE {v['rmse']:.4f}  MAE {v['mae']:.4f}{cov}")
    print(f"  percentile-scale predictive intervals clipped at 0 or 1: {r['loeo']['_clipped_intervals_percentile_scale']}")
    for k in ("p", "z"):
        sds, ratio, n = r["spread_" + k]; print(f"  within-rider spread by quintile of rider mean, {k} scale: {[round(x, 3) for x in sds]}  max/min {ratio:.2f}  ({n} riders with 3+ Tours)")
    a = r["agree"]; print(f"  orderings: Spearman {a['spearman']:.4f}; top-10 overlap {a['top10']}/10, top-20 {a['top20']}/20, top-50 {a['top50']}/50; {a['moved_over_10']} of {a['riders']} riders move more than 10 places")
