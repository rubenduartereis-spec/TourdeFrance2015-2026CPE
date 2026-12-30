"""How much do the six disputed stage labels matter? Recompute the dashboard's v2 specialisation under three label sets
(final / legacy / Wikipedia as published) and compare riders with >= 15 stages. Writes docs/validation/label_sensitivity.csv."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src"))
import stage_types as ST, tdfmetrics as M

d = pd.read_csv(R / "data/processed/stage_results.csv"); T = ST.table().set_index(["year", "stage"]); disp = T[T.status.isin(["disputed", "override"])]
KI = {"flat": 0, "hilly": 1, "mountain": 2, "itt": 3}
def labels(col):
    lab = T.final.to_dict()
    if col != "final": lab.update(disp[col].dropna().to_dict())
    return lab
def spec(col, min_n=15):
    lab = labels(col); k = np.array([KI[lab[(y, s)]] for y, s in zip(d.year, d.stage)])
    x = d.assign(k=k, key_i=pd.factorize(d.key)[0]); n = np.zeros((x.key_i.max() + 1, 4)); s1 = n.copy(); s2 = n.copy()
    np.add.at(n, (x.key_i, x.k), 1); np.add.at(s1, (x.key_i, x.k), x.P); np.add.at(s2, (x.key_i, x.k), x.P ** 2)
    with np.errstate(all="ignore"): m = np.where(n > 0, s1 / n, np.nan); ss = np.where(n > 0, s2 - n * m ** 2, np.nan)
    D, L = M.v2_specialisation(n, m, ss); ok = n.sum(1) >= min_n
    dom = np.where(np.nanmax(np.where(np.isnan(D), -9, D), 1) >= .08, np.nanargmax(np.where(np.isnan(D), -9, D), 1), -1)
    return D[ok], dom[ok]
base, bdom = spec("final"); out = []
for col in ("legacy", "wikipedia"):
    D, dom = spec(col); r = [np.corrcoef(base[:, j][ok], D[:, j][ok])[0, 1] for j in range(4) for ok in [~np.isnan(base[:, j]) & ~np.isnan(D[:, j])]]
    out.append({"alternative": col, "riders": len(base), **{f"r_{t}": round(v, 4) for t, v in zip(KI, r)},
                "max_abs_diff": round(float(np.nanmax(np.abs(base - D))), 4), "profile_changed": int((bdom != dom).sum()), "profile_changed_pct": round(100 * (bdom != dom).mean(), 2)})
o = pd.DataFrame(out); o.to_csv(R / "docs/validation/label_sensitivity.csv", index=False); print(o.to_string(index=False))
