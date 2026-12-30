#!/usr/bin/env python3
"""Fetch the men's Tour de France stage rankings from 2015 onwards with LeTourDataSet's own scraper. Run it LOCALLY, on your own machine.

Why a wrapper: LeTourDataSet's `make update` downloads every edition since 1903 and six ranking types per stage (roughly 14,000 requests).
This project needs 2015 onwards and the 'Individual (Stage)' ranking only (roughly 250 requests), which is much faster and kinder to
letour.fr's servers. The wrapper reuses LeTourDataSet's code unchanged and only narrows what it requests.

Usage     python tools/ltd_fetch_since_2015.py --ltd path/to/LeTourDataSet [--from-year 2015] [--out data/raw/ltd] [--concurrency 3]
Needs     pip install aiohttp beautifulsoup4 lxml pandas requests rich      (LeTourDataSet itself need not be installed, only cloned)
Tested    against LeTourDataSet commit c3779209e1084d99837badbd690ca9e1af33db1d (it relies on two private attributes, checked at start-up)
Next      python src/ingest_letour.py data/raw/ltd/TDF_All_Rankings_History_2015plus.csv && python src/build_v3.py && python src/make_standalone.py
"""
import argparse, asyncio, datetime as dt, hashlib, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
NOTICE = """Before you continue
- This downloads results pages from letour.fr, the Tour's official site, using LeTourDataSet's scraper.
- letour.fr's terms (ASO) do not allow automated extraction or republication without authorisation. Use it for personal, non-commercial study only.
- The downloaded tables stay on this machine (they are git-ignored) and must not be committed, published or shared.
- Requests are throttled (--concurrency, default 3); do not raise it, and do not run this repeatedly."""

def year_of(url):
    m = re.search(r"(\d{4})", url); return int(m[1]) if m else None

def fetch(ltd, from_year=2015, out=ROOT / "data/raw/ltd", concurrency=3):
    """Run LeTourDataSet's Scraper for editions >= from_year and the 'Individual (Stage)' ranking only; write three CSVs and a manifest."""
    sys.path.insert(0, str(Path(ltd) / "src"))
    try: from letourdataset import scraper as S
    except ImportError as e: raise SystemExit(f"cannot import letourdataset from {ltd}/src ({e}); did you clone LeTourDataSet and pip install its dependencies?")
    if not (hasattr(S, "Scraper") and hasattr(S, "MAX_CONCURRENT_REQUESTS")): raise SystemExit("this LeTourDataSet version is not the one the wrapper was tested with")
    S.MAX_CONCURRENT_REQUESTS = int(concurrency); sc = S.Scraper(history_page="https://www.letour.fr/en/history")
    if not (hasattr(sc, "_links") and hasattr(sc, "_ranking_types")): raise SystemExit("this LeTourDataSet version is not the one the wrapper was tested with; use `make update` and pass its CSV to src/ingest_letour.py --years")
    sc._links = [u for u in sc._links if (year_of(u) or 0) >= from_year]; sc._ranking_types = {"Individual (Stage)": "ite"}
    if not sc._links: raise SystemExit(f"no edition links from {from_year} onwards were found on the history page")
    print(f"fetching {len(sc._links)} editions (from {from_year}), ranking type 'Individual (Stage)' only, concurrency {concurrency}")
    stages, riders, allr = asyncio.run(sc.run()); out = Path(out); out.mkdir(parents=True, exist_ok=True); lines = []
    for name, df in (("TDF_Stages_History", stages), ("TDF_Riders_History", riders), ("TDF_All_Rankings_History", allr)):
        df = df[df.Year >= from_year]; p = out / f"{name}_{from_year}plus.csv"; tmp = p.with_suffix(".part"); df.to_csv(tmp, index=False); tmp.replace(p)
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}  rows={len(df)}")
    try: commit = subprocess.run(["git", "-C", str(ltd), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20).stdout.strip() or "unknown"
    except Exception: commit = "unknown"
    with open(out / "MANIFEST.txt", "a", encoding="utf-8") as f: f.write(f"# {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC, LeTourDataSet {commit}, from {from_year}\n" + "\n".join(lines) + "\n")
    per = allr[allr.Year >= from_year].groupby("Year").agg(stages=("Stages", "nunique"), rows=("Rank", "size")); print(per.to_string())
    return per

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--ltd", required=True, help="path to your clone of LeTourDataSet")
    ap.add_argument("--from-year", type=int, default=2015); ap.add_argument("--out", default=str(ROOT / "data/raw/ltd")); ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--yes", action="store_true", help="accept the notice without being asked"); a = ap.parse_args(); print(NOTICE)
    if not a.yes and (not sys.stdin.isatty() or input('Type "yes" to continue: ').strip().lower() != "yes"): raise SystemExit("aborted: the notice was not accepted")
    fetch(a.ltd, a.from_year, a.out, a.concurrency)
