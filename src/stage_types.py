"""Stage terrain labels with provenance.

Classes: flat, hilly, mountain, itt (individual time trial) and ttt (team time trial).
Wikipedia's 'medium mountain' counts as hilly and 'high mountain' as mountain (the same mapping as the legacy 2015-17 table).
Precedence: documented decision (data/raw/stage_types_override.csv, with the evidence) > Wikipedia stage table > legacy source.
Status: agreed (both sources), wikipedia only, legacy only, disputed (sources differ, nothing decided), override (decision changes
Wikipedia's label), checked (decision reviewed the conflict and kept Wikipedia's label).
Run `python src/stage_types.py` to write data/derived/stage_types_final.csv and list disagreements."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data" / "raw"
WK = {"F": "flat", "H": "hilly", "MM": "hilly", "M": "mountain", "ITT": "itt", "MTT": "itt", "TTT": "ttt"}
LEG = {"Flat stage": "flat", "Medium mountain stage": "hilly", "High mountain stage": "mountain", "Individual time trial": "itt",
       "Mountain time trial": "itt", "Team time trial": "ttt"}

def table() -> pd.DataFrame:
    src = {}
    def put(k, y, s, t): src.setdefault((int(y), int(s)), {})[k] = t
    a = pd.read_csv(RAW / "tdf_stages_2015_2017.csv")
    for y, s, t in zip(a.year, a.Stage, a.Type): put("legacy", y, s, LEG[t])
    h = pd.read_csv(RAW / "stage_types_2018_2019.csv")
    for y, s, t in zip(h.year, h.stage, h.type): put("legacy", y, s, t)
    b = pd.read_csv(RAW / "2025_stages.csv")
    for s, t in zip(b.stage, b.type): put("legacy", 2025, s, "itt" if "trial" in t else t)
    w = pd.read_csv(RAW / "open" / "wikipedia_stages.csv")
    for y, s, t in zip(w.year, w.stage, w.type): put("wikipedia", y, s, WK[t])
    o = pd.read_csv(RAW / "stage_types_override.csv")
    for y, s, t in zip(o.year, o.stage, o.type): put("override", y, s, t)
    rows = []
    for (y, s), d in sorted(src.items()):
        lg, wk, ov = d.get("legacy"), d.get("wikipedia"), d.get("override")
        final = ov or wk or lg
        st = ("override" if ov and wk and ov != wk else "checked" if ov else "agreed" if lg and wk and lg == wk
              else "disputed" if lg and wk else "wikipedia only" if wk else "legacy only")
        rows.append((y, s, final, wk, lg, ov, st))
    return pd.DataFrame(rows, columns=["year", "stage", "final", "wikipedia", "legacy", "override", "status"])

if __name__ == "__main__":
    t = table(); (ROOT / "data/derived").mkdir(parents=True, exist_ok=True); t.to_csv(ROOT / "data/derived/stage_types_final.csv", index=False)
    print(t.groupby(["year", "status"]).size().unstack(fill_value=0).to_string()); print(t[t.status.isin(["disputed", "override", "checked"])].to_string(index=False))
    print("stages per year:", t.groupby("year").size().to_dict())
