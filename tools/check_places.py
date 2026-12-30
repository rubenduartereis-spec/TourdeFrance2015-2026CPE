"""Re-verify data/raw/open/place_coordinates.csv against the open GeoNames extract it was built from (standard library only).

Input : the GeoNames-derived city list (CC BY 4.0), path given on the command line:
        https://raw.githubusercontent.com/lutangar/cities.json/master/cities.json     (sha256: see docs/DATA_SOURCES.md)
Checks: (1) every `geonames` row names one record (name|country|admin2) of that list, unique in the list, and its latitude and longitude equal the
        record's, rounded to 0.001 degree;  (2) every other row (Wikipedia, web, by hand) names such a record as its anchor, equal to the stated
        anchor coordinates, and the point lies within max_km of it (a guard against typing errors, not a claim of accuracy).
Exit code 0 only if every row passes.

Usage : python3 -I tools/check_places.py PATH/cities.json"""
import csv, json, math, sys
from pathlib import Path

CSV = Path(__file__).resolve().parents[1] / "data/raw/open/place_coordinates.csv"


def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def main(src):
    idx = {}
    for r in json.load(open(src, encoding="utf-8")): idx.setdefault((r["name"], r["country"], r["admin2"]), []).append(r)
    rows = list(csv.DictReader(open(CSV, encoding="utf-8", newline=""))); bad = []
    for r in rows:
        ref = r["reference"] if r["source"] == "geonames" else r["anchor"]; key = tuple(ref.split("|")); m = idx.get(key, [])
        if len(m) != 1: bad.append((r["place"], f"{ref}: {len(m)} records in the list")); continue
        g = (round(float(m[0]["lat"]), 3), round(float(m[0]["lng"]), 3))
        if r["source"] == "geonames":
            if g != (float(r["lat"]), float(r["lon"])): bad.append((r["place"], f"{ref}: list says {g}, table says {r['lat']}, {r['lon']}"))
        else:
            if g != (float(r["anchor_lat"]), float(r["anchor_lon"])): bad.append((r["place"], f"anchor {ref}: list says {g}, table says {r['anchor_lat']}, {r['anchor_lon']}"))
            d = hav((float(r["lat"]), float(r["lon"])), g)
            if d > float(r["max_km"]): bad.append((r["place"], f"{d:.1f} km from its anchor, limit {r['max_km']} km"))
    n = {s: sum(r["source"] == s for r in rows) for s in ("geonames", "wikipedia", "web", "hand")}
    print(f"{len(rows)} places checked ({n['geonames']} GeoNames, {n['wikipedia']} Wikipedia, {n['web']} web, {n['hand']} by hand): {'all consistent' if not bad else str(len(bad)) + ' problem(s)'}")
    for b in bad: print("  FAIL", *b)
    return not bad


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(0 if main(sys.argv[1]) else 1)
