"""Stage dates and rest days for all 12 editions -> data/derived/stage_calendar.csv

Dates come from the Wikipedia stage tables (data/raw/open/wikipedia_stages.csv, 2015-2024 and 2026) and from the 2025 stage list
(data/raw/2025_stages.csv). A rest day is any gap of two or more days between consecutive stages (the 2022 transfer day counts as one).
Run `python src/stage_calendar.py` to rewrite the CSV; `build_core.py` does it automatically."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]; RAW = ROOT / "data" / "raw"; DER = ROOT / "data" / "derived"


def calendar(write=True):
    """Return (calendar frame, {year: [stage before rest day 1, stage before rest day 2]}) and write data/derived/stage_calendar.csv."""
    w = pd.read_csv(RAW / "open" / "wikipedia_stages.csv"); dm = w.date.str.split("-", expand=True).astype(int)
    c = pd.DataFrame({"year": w.year, "stage": w.stage, "date": pd.to_datetime(dict(year=w.year, month=dm[1], day=dm[0]))})
    b = pd.read_csv(RAW / "2025_stages.csv"); c = pd.concat([c, pd.DataFrame({"year": 2025, "stage": b.stage, "date": pd.to_datetime(b.day)})], ignore_index=True)
    c = c.sort_values(["year", "stage"]).reset_index(drop=True); c["gap"] = c.groupby("year").date.diff(-1).abs().dt.days
    rest = {int(y): [int(s) for s in x.stage[x.gap >= 2]] for y, x in c.groupby("year")}
    main = {y: (r[-2:] if len(r) >= 2 else [9, 15]) for y, r in rest.items()}                # the 2022 early transfer rest day is ignored
    c["rest_after"] = [int(s in rest[int(y)]) for y, s in zip(c.year, c.stage)]
    if write:
        DER.mkdir(parents=True, exist_ok=True)
        c.assign(date=c.date.dt.strftime("%Y-%m-%d"))[["year", "stage", "date", "rest_after"]].to_csv(DER / "stage_calendar.csv", index=False)
    return c, main


if __name__ == "__main__":
    c, main = calendar(); print(len(c), "stages;", "rest days after stage", main)
