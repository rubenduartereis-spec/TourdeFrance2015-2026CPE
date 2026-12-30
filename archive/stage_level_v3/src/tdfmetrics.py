"""tdfmetrics: metrics for *results* data (stage positions) in road cycling.

Notation: rider i, edition e, terrain k, stage s; r = position among N classified riders (1 = best).
 P = 1-(r-1)/(N-1) ∈ [0,1]   share of the peloton beaten (interpretable; used for display)
 z = Φ⁻¹((N-r+5/8)/(N+1/4))  Blom normal scores (≈N(0,1) within a stage; used for modelling: unbounded and symmetric)

Hierarchical model on z, fitted by REML:
 z_{i,e,k,s} = μ_k + a_i + c_{i,e} + b_{i,k} + ε,   ε ~ N(0, σ²_k)
 a_i ~ N(0,τa²) general ability · c_{i,e} ~ N(0,τe²) form in edition e · b_{i,k} ~ N(0,τb²) specialisation in terrain k.
Specialisation is shrunk towards the rider's *own* ability (b→0), not towards the global terrain mean.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, special, stats
from scipy.linalg import solve_triangular

TERRAINS = ("flat", "hilly", "mountain", "itt")
G = 9.80665


# ------------------------------------------------------------------ 1. position transforms
def pct_beaten(rank, N):
    """P = 1-(r-1)/(N-1): share of the other classified riders the rider beat (1 = winner, 0 = last)."""
    rank, N = np.asarray(rank, float), np.asarray(N, float)
    return 1.0 - (rank - 1.0) / (N - 1.0)


def normal_score(rank, N):
    """Blom normal score: Φ⁻¹((N-r+5/8)/(N+1/4)). Higher = better; ≈N(0,1) among the classified riders of a stage."""
    rank, N = np.asarray(rank, float), np.asarray(N, float)
    return stats.norm.ppf((N - rank + 0.625) / (N + 0.25))


def beta_consistency(m, s2):
    """1 - s²/(m(1-m)). For a Beta(a,b), Var = m(1-m)/(a+b+1) ⇒ this is φ/(φ+1), φ=a+b (precision). Uniform ⇒ 2/3."""
    m, s2 = np.asarray(m, float), np.asarray(s2, float)
    return 1.0 - s2 / (m * (1.0 - m))


# ------------------------------------------------------------------ 2. cells (rider × edition × terrain)
@dataclass
class Cells:
    rider: np.ndarray   # rider code (0..R-1), contiguous
    ed: np.ndarray      # edition (year)
    k: np.ndarray       # terrain 0..3
    n: np.ndarray       # number of stages in the cell
    ybar: np.ndarray    # mean of z in the cell
    ssw: np.ndarray     # within-cell sum of squares
    riders: np.ndarray  # rider labels
    starts: np.ndarray
    ends: np.ndarray


def make_cells(df: pd.DataFrame, rider="rider", edition="year", terrain="type", y="z") -> Cells:
    t = df[terrain]
    if not pd.api.types.is_numeric_dtype(t):      # text ('flat', ...) -> code 0..3 (robust to pandas 3's `str` dtype)
        t = t.map({n: i for i, n in enumerate(TERRAINS)})
        if t.isna().any():
            raise ValueError("unknown terrain: expected one of %s" % (TERRAINS,))
    x = pd.DataFrame({"rider": df[rider].to_numpy(), "ed": df[edition].to_numpy(), "k": np.asarray(t, int), "y": df[y].to_numpy(float)})
    x["y2"] = x.y ** 2
    g = x.groupby(["rider", "ed", "k"], sort=True).agg(n=("y", "size"), s1=("y", "sum"), s2=("y2", "sum")).reset_index()
    g["ybar"] = g.s1 / g.n
    g["ssw"] = (g.s2 - g.n * g.ybar ** 2).clip(lower=0)
    code, uniq = pd.factorize(g.rider, sort=True)
    starts = np.flatnonzero(np.r_[True, code[1:] != code[:-1]])
    ends = np.r_[starts[1:], len(g)]
    return Cells(code, g.ed.to_numpy(), g.k.to_numpy(), g.n.to_numpy(float), g.ybar.to_numpy(), g.ssw.to_numpy(), np.asarray(uniq), starts, ends)


def terrain_summaries(c: Cells):
    """Aggregates the cells to rider×terrain: (n, mean, within sum of squares), the format used by the v2 method."""
    R = len(c.riders)
    n = np.zeros((R, 4)); s1 = np.zeros((R, 4)); s2 = np.zeros((R, 4)); sw = np.zeros((R, 4))
    np.add.at(n, (c.rider, c.k), c.n); np.add.at(s1, (c.rider, c.k), c.n * c.ybar)
    np.add.at(s2, (c.rider, c.k), c.n * c.ybar ** 2); np.add.at(sw, (c.rider, c.k), c.ssw)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = np.where(n > 0, s1 / n, np.nan)
        ss = np.where(n > 0, sw + s2 - n * m ** 2, np.nan)
    return n, m, ss


# ------------------------------------------------------------------ 3. REML for the hierarchical model
def _precompute(c: Cells):
    pre = []
    for a, b in zip(c.starts, c.ends):
        ed, k = c.ed[a:b], c.k[a:b]
        SE = (ed[:, None] == ed[None, :]).astype(float)
        SK = (k[:, None] == k[None, :]).astype(float)
        X = np.zeros((b - a, 4)); X[np.arange(b - a), k] = 1.0
        pre.append((SE, SK, X, c.ybar[a:b], c.n[a:b], k))
    return pre


def _within(c: Cells):
    return np.bincount(c.k, weights=c.n - 1, minlength=4), np.bincount(c.k, weights=c.ssw, minlength=4)


def _nll(theta, pre, dfk, ssk, want_mu=False):
    """Negative REML log-likelihood (up to constants). θ = [ln σ²_k (4), ln τa², ln τe², ln τb²]."""
    s2 = np.exp(theta[:4]); ta, te, tb = np.exp(theta[4:7])
    XtX = np.zeros((4, 4)); Xty = np.zeros(4); yy = 0.0; logdet = 0.0
    for SE, SK, X, y, n, k in pre:
        C = ta + te * SE + tb * SK
        C[np.diag_indices_from(C)] += s2[k] / n
        try:
            L = np.linalg.cholesky(C)
        except np.linalg.LinAlgError:
            return 1e12
        LX = solve_triangular(L, X, lower=True, check_finite=False)
        Ly = solve_triangular(L, y, lower=True, check_finite=False)
        XtX += LX.T @ LX; Xty += LX.T @ Ly; yy += float(Ly @ Ly); logdet += 2.0 * np.log(np.diag(L)).sum()
    mu = np.linalg.solve(XtX, Xty)
    val = 0.5 * (logdet + (yy - float(Xty @ mu)) + np.linalg.slogdet(XtX)[1] + float((dfk * np.log(s2) + ssk / s2).sum()))
    return (val, mu) if want_mu else val


def fit_reml(c: Cells, theta0=None, maxiter=150) -> dict:
    pre = _precompute(c); dfk, ssk = _within(c)
    if theta0 is None:
        s20 = np.clip(np.where(dfk > 0, ssk / np.maximum(dfk, 1), 0.8), 0.05, 3.0)
        theta0 = np.r_[np.log(s20), np.log([0.15, 0.05, 0.05])]
    f = lambda th: _nll(th, pre, dfk, ssk)
    res = optimize.minimize(f, theta0, method="L-BFGS-B", bounds=[(-6, 2)] * 4 + [(-9, 1.5)] * 3, options={"maxiter": maxiter, "ftol": 1e-11})
    val, mu = _nll(res.x, pre, dfk, ssk, want_mu=True)
    return {"theta": res.x, "mu": mu, "nll": val, "success": bool(res.success), "nit": int(res.nit), "pre": pre, "f": f}


def variance_components(fit: dict, with_se=True) -> pd.DataFrame:
    """Variance components (σ²_k per terrain, τa², τe², τb²) with Wald 95% CIs on the log scale (numerical Hessian)."""
    th = fit["theta"]; names = [f"sigma2_{t}" for t in TERRAINS] + ["tau2_rider (a)", "tau2_rider×edition (c)", "tau2_rider×terrain (b)"]
    se = np.full(7, np.nan)
    if with_se:
        try:
            h, f = 1e-3, fit["f"]; H = np.zeros((7, 7))
            for i in range(7):
                for j in range(i, 7):
                    ei = np.zeros(7); ej = np.zeros(7); ei[i] = h; ej[j] = h
                    H[i, j] = H[j, i] = (f(th + ei + ej) - f(th + ei - ej) - f(th - ei + ej) + f(th - ei - ej)) / (4 * h * h)
            se = np.sqrt(np.diag(np.linalg.inv(H)))
        except Exception:
            pass
    v = np.exp(th)
    return pd.DataFrame({"parametro": names, "estimativa": v, "ic95_inf": v * np.exp(-1.96 * se), "ic95_sup": v * np.exp(1.96 * se)})


def posterior(c: Cells, fit: dict, n_draws=2000, seed=1, thr=0.7):
    """BLUP predictions and (plug-in) posterior uncertainty per rider, per rider×terrain and per rider×edition.

    Returns (riders, forms, reliability). 'p_best_t' = P(terrain t is the one where the rider stands out most, among the
    observed terrains) by Monte Carlo over the joint posterior of b."""
    th, mu = fit["theta"], fit["mu"]; s2 = np.exp(th[:4]); ta, te, tb = np.exp(th[4:7]); rng = np.random.default_rng(seed)
    rows, forms = [], []; va, vc, vb = [], [], []
    for r, (a, b) in enumerate(zip(c.starts, c.ends)):
        SE, SK, X, y, n, k = fit["pre"][r]; ed = c.ed[a:b]
        eds, ks = np.unique(ed), np.unique(k); E, K = len(eds), len(ks)
        Z = np.hstack([np.ones((b - a, 1)), (ed[:, None] == eds[None, :]).astype(float), (k[:, None] == ks[None, :]).astype(float)])
        g = np.r_[ta, np.full(E, te), np.full(K, tb)]
        C = (Z * g) @ Z.T; C[np.diag_indices_from(C)] += s2[k] / n
        ZtW = Z.T @ np.linalg.inv(C)
        m = g * (ZtW @ (y - X @ mu)); V = np.diag(g) - (g[:, None] * (ZtW @ Z)) * g[None, :]
        row = {"rider": c.riders[r], "n_stages": int(n.sum()), "n_editions": E, "a": m[0], "a_sd": np.sqrt(V[0, 0])}
        va.append(V[0, 0]); vc += list(np.diag(V)[1:1 + E]); vb += list(np.diag(V)[1 + E:])
        for t in range(4):
            for col in ("level", "level_sd", "b", "b_sd", "p_best", "p_pos", "n"):
                row[f"{col}_{TERRAINS[t]}"] = np.nan
        if K >= 2:
            draws = rng.multivariate_normal(m[1 + E:], V[1 + E:, 1 + E:], size=n_draws, method="eigh")
            best = np.bincount(draws.argmax(axis=1), minlength=K) / n_draws; pos = (draws > 0).mean(axis=0)
        else:
            best = np.full(K, np.nan); pos = np.full(K, np.nan)
        for j, t in enumerate(ks):
            i = 1 + E + j; nm = TERRAINS[t]
            row[f"b_{nm}"] = m[i]; row[f"b_sd_{nm}"] = np.sqrt(V[i, i]); row[f"level_{nm}"] = mu[t] + m[0] + m[i]
            row[f"level_sd_{nm}"] = np.sqrt(V[0, 0] + V[i, i] + 2 * V[0, i]); row[f"p_best_{nm}"] = best[j]; row[f"p_pos_{nm}"] = pos[j]
            row[f"n_{nm}"] = int(n[k == t].sum())
        rows.append(row)
        for j, e in enumerate(eds):
            forms.append({"rider": c.riders[r], "year": int(e), "form": m[0] + m[1 + j], "form_sd": np.sqrt(V[0, 0] + V[1 + j, 1 + j] + 2 * V[0, 1 + j]), "n": int(n[ed == e].sum())})
    rel = {"a": 1 - np.mean(va) / ta, "c": 1 - np.mean(vc) / te, "b": 1 - np.mean(vb) / tb}
    riders = pd.DataFrame(rows)
    pb = riders[[f"p_best_{t}" for t in TERRAINS]].to_numpy()
    top = np.nanargmax(np.where(np.isnan(pb), -1, pb), axis=1); ok = np.nanmax(np.where(np.isnan(pb), -1, pb), axis=1) >= thr
    riders["profile"] = np.where(ok, np.array(TERRAINS)[top], "all-rounder")
    riders.loc[riders[[f"b_{t}" for t in TERRAINS]].notna().sum(axis=1) < 2, "profile"] = "n/d (1 terreno)"
    return riders, pd.DataFrame(forms), rel


def simulate_cells(c: Cells, theta, mu, rng):
    """Synthetic data for the SAME design (same cells and sizes), with known parameters. Returns (Cells, truth)."""
    s2 = np.exp(theta[:4]); ta, te, tb = np.exp(theta[4:7]); a = rng.normal(0, np.sqrt(ta), len(c.riders))
    ce, bk = {}, {}; ybar = np.empty(len(c.n)); ssw = np.zeros(len(c.n))
    for i in range(len(c.n)):
        r, e, k = int(c.rider[i]), int(c.ed[i]), int(c.k[i])
        if (r, e) not in ce: ce[(r, e)] = rng.normal(0, np.sqrt(te))
        if (r, k) not in bk: bk[(r, k)] = rng.normal(0, np.sqrt(tb))
        ybar[i] = mu[k] + a[r] + ce[(r, e)] + bk[(r, k)] + rng.normal(0, np.sqrt(s2[k] / c.n[i]))
        if c.n[i] > 1: ssw[i] = s2[k] * rng.chisquare(c.n[i] - 1)
    return Cells(c.rider, c.ed, c.k, c.n, ybar, ssw, c.riders, c.starts, c.ends), {"a": a, "c": ce, "b": bk}


# ------------------------------------------------------------------ 4. v2 method (faithful port of the dashboard's JS), for comparison
def v2_shrink(m, ss, n):
    """Method-of-moments shrinkage of dashboard v2: pooled within variance, *unweighted* mean of the means."""
    m, ss, n = (np.asarray(x, float) for x in (m, ss, n))
    df = np.maximum(n - 1, 0).sum(); sw = ss.sum() / df if df > 0 else 0.08; mu = m.mean()
    t2 = max(0.0, (m.var(ddof=1) if len(m) > 1 else 0.0) - np.mean(sw / n)); v = sw / n
    B = v / (v + t2) if t2 > 0 else np.ones_like(v)
    return B * mu + (1 - B) * m, np.sqrt(B * t2)


def v2_specialisation(n, m, ss):
    """d_ik = shrunk level in terrain k − mean of the shrunk levels over the observed terrains (as in v2)."""
    R = n.shape[0]; L = np.full((R, 4), np.nan)
    for k in range(4):
        idx = np.flatnonzero(n[:, k] > 0)
        if len(idx) >= 2:
            L[idx, k] = v2_shrink(m[idx, k], ss[idx, k], n[idx, k])[0]
    with np.errstate(all="ignore"):
        return L - np.nanmean(L, axis=1, keepdims=True), L


# ------------------------------------------------------------------ 5. moderated variance (Smyth 2004)
def _trigamma_inverse(x: float) -> float:
    if x > 1e7: return 1.0 / np.sqrt(x)
    if x < 1e-6: return 1.0 / x
    y = 0.5 + 1.0 / x
    for _ in range(50):
        tri = special.polygamma(1, y); dif = tri * (1 - tri / x) / special.polygamma(2, y); y += dif
        if -dif / y < 1e-8: break
    return y


def fit_prior_variance(s2, df):
    """Method-of-moments estimator of (s0², d0) of the scaled inverse-chi-squared prior for sample variances s2 with df degrees of freedom."""
    s2, df = np.asarray(s2, float), np.asarray(df, float); ok = (df >= 1) & (s2 > 0); s2, df = s2[ok], df[ok]
    z = np.log(s2) - special.digamma(df / 2) + np.log(df / 2); ev = z.var(ddof=1) - np.mean(special.polygamma(1, df / 2))
    if ev <= 0: return float(np.exp(z.mean())), np.inf
    d0 = 2 * _trigamma_inverse(ev)
    return float(np.exp(z.mean() + special.digamma(d0 / 2) - np.log(d0 / 2))), float(d0)


def moderated_variance(s2, df, s0, d0):
    s2, df = np.asarray(s2, float), np.asarray(df, float)
    if not np.isfinite(d0):
        return np.full_like(s2, s0)
    return (d0 * s0 + df * np.nan_to_num(s2)) / (d0 + df)


# ------------------------------------------------------------------ 6. reliability
def split_half_reliability(values: dict, min_n=8, reps=200, seed=0):
    """values: {rider: array of scores}. Mean of each half (random split of stages), correlation across riders and
    Spearman–Brown correction 2r/(1+r). Returns (median, p2.5, p97.5, n_riders)."""
    rng = np.random.default_rng(seed); arr = [np.asarray(v, float) for v in values.values() if len(v) >= min_n]
    out = []
    for _ in range(reps):
        a, b = [], []
        for v in arr:
            p = rng.permutation(len(v)); h = len(v) // 2; a.append(v[p[:h]].mean()); b.append(v[p[h:2 * h]].mean())
        r = np.corrcoef(a, b)[0, 1]; out.append(2 * r / (1 + r))
    return float(np.median(out)), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), len(arr)


# ------------------------------------------------------------------ 7. cycling physics (Martin et al. 1998, J Appl Biomech 14:276)
def power_required(v, grade=0.0, mass=75.0, cda=0.30, crr=0.004, rho=1.225, eta=0.975, wind=0.0):
    """Power (W) at the pedals for speed v (m/s) on a gradient `grade` (m/m): gravity + rolling + aerodynamics, ÷ efficiency."""
    th = np.arctan(grade)
    return (mass * G * (np.sin(th) + crr * np.cos(th)) * v + 0.5 * rho * cda * (v + wind) ** 2 * v) / eta


def speed_from_power(p, grade=0.0, **kw):
    """Inverse of power_required (monotonic in v ≥ 0): speed (m/s) for power p (W)."""
    return optimize.brentq(lambda v: power_required(v, grade, **kw) - p, 1e-3, 40.0)


def vam(delta_h_m, seconds):
    """Mean ascent speed (m/h) = altitude gain ÷ time."""
    return delta_h_m / (seconds / 3600.0)


def wkg_from_climb(vam_mh, grade, rider_mass=65.0, bike_mass=6.8, **kw):
    """W/kg estimated from VAM and gradient (no wind, steady state)."""
    th = np.arctan(grade); v = (vam_mh / 3600.0) / np.sin(th)
    return power_required(v, grade, mass=rider_mass + bike_mass, **kw) / rider_mass


def power_time_elasticity(v, grade=0.0, mass=75.0, cda=0.30, crr=0.004, rho=1.225, eta=0.975):
    """ε = d ln P / d ln v = (3·P_aero + P_rolling + P_gravity)/P_total: ε≈3 on fast flat roads, ≈1 on a steep climb."""
    th = np.arctan(grade); pg = mass * G * np.sin(th) * v; pr = mass * G * crr * np.cos(th) * v; pa = 0.5 * rho * cda * v ** 3
    return (3 * pa + pr + pg) / (pa + pr + pg)


def power_deficit_from_time_gap(delta, eps):
    """Relative power deficit of a rider who takes (1+δ)·t_winner, with constant elasticity ε: 1-(1+δ)^(-ε)."""
    return 1.0 - (1.0 + np.asarray(delta, float)) ** (-eps)
