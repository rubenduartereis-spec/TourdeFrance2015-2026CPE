"""Base map for the route panel -> dashboard/geo.js (standard library only).

Input : Natural Earth 1:10m "admin 0 - countries" GeoJSON (public domain), path given on the command line.
        https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson
        sha256 of the file used: see docs/DATA_SOURCES.md
Steps : keep the countries in KEEP; clip every ring to BOX (Sutherland-Hodgman); simplify with Douglas-Peucker in degrees (finer for the
        countries the Tour visits, coarser for distant neighbours); round to 0.01 degree (about 1 km); drop specks; delta-encode.
Output: window.GEO = {box, c: [[iso3, [ring, ...]], ...], t: reference towns, r: mountain-range labels}
        a ring is [x0, y0, dx, dy, dx, dy, ...] in hundredths of a degree (longitude, latitude); coordinates are shown only as 0.01-degree geometry.

Usage : python3 -I tools/build_geo.py PATH/ne_10m_admin_0_countries.geojson"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOX = (-11.0, 36.5, 21.0, 58.0)                                          # west, south, east, north (degrees)
KEEP = {"FRA": .008, "BEL": .01, "NLD": .01, "LUX": .01, "CHE": .012, "AND": .004, "MCO": .002, "ESP": .02, "ITA": .02, "DEU": .02, "DNK": .02,
        "GBR": .05, "IRL": .06, "SWE": .05, "AUT": .04, "LIE": .004, "CZE": .06, "POL": .06, "SVN": .05, "HRV": .06, "SMR": .004, "PRT": .06}
MINAREA = .0006                                                           # square degrees (about 7 km2): smaller rings are specks
# Reference towns (name, latitude, longitude) and range labels (name, candidate positions as latitude, longitude): orientation only, rounded to 0.01 degree.
TOWNS = [("Paris", 48.86, 2.35), ("Lyon", 45.76, 4.84), ("Marseille", 43.30, 5.37), ("Toulouse", 43.60, 1.44), ("Bordeaux", 44.84, -0.58),
         ("Nantes", 47.22, -1.55), ("Strasbourg", 48.58, 7.75), ("Lille", 50.63, 3.06), ("Brussels", 50.85, 4.35), ("Amsterdam", 52.37, 4.90),
         ("Cologne", 50.94, 6.96), ("Geneva", 46.20, 6.14), ("Turin", 45.07, 7.69), ("Milan", 45.46, 9.19), ("Barcelona", 41.39, 2.17),
         ("Bilbao", 43.26, -2.93), ("Copenhagen", 55.68, 12.57), ("Hamburg", 53.55, 9.99), ("Florence", 43.77, 11.26), ("Rennes", 48.11, -1.68)]
RANGES = [("Pyrenees", [(42.45, 0.35), (42.45, -0.9), (42.35, 1.6), (42.8, -1.3), (42.45, 2.5)]), ("Alps", [(45.55, 7.6), (44.35, 7.05), (46.2, 8.2)]),
          ("Massif Central", [(44.55, 2.95), (45.9, 2.55), (44.2, 3.5)]), ("Jura", [(46.75, 6.0), (47.05, 6.55)]), ("Vosges", [(48.2, 7.1), (47.9, 6.55)])]


def clip(ring, box):
    """Sutherland-Hodgman against the four sides of an axis-aligned box; ring is a closed list of (x, y)."""
    w, s, e, n = box
    for inside, cut in (
        (lambda p: p[0] >= w, lambda a, b: (w, a[1] + (b[1] - a[1]) * (w - a[0]) / (b[0] - a[0]))),
        (lambda p: p[0] <= e, lambda a, b: (e, a[1] + (b[1] - a[1]) * (e - a[0]) / (b[0] - a[0]))),
        (lambda p: p[1] >= s, lambda a, b: (a[0] + (b[0] - a[0]) * (s - a[1]) / (b[1] - a[1]), s)),
        (lambda p: p[1] <= n, lambda a, b: (a[0] + (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]), n))):
        out, pts = [], ring[:-1]
        if not pts: return []
        for i, b in enumerate(pts):
            a = pts[i - 1]
            if inside(b):
                if not inside(a): out.append(cut(a, b))
                out.append(b)
            elif inside(a): out.append(cut(a, b))
        if not out: return []
        ring = out + [out[0]]
    return ring


def dp(pts, tol):
    """Douglas-Peucker on an open polyline (iterative)."""
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop(); (x1, y1), (x2, y2) = pts[i], pts[j]; dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** .5; best, k = -1.0, -1
        for m in range(i + 1, j):
            x, y = pts[m]; d = abs(dy * (x - x1) - dx * (y - y1)) / L if L else ((x - x1) ** 2 + (y - y1) ** 2) ** .5
            if d > best: best, k = d, m
        if best > tol: keep[k] = True; stack += [(i, k), (k, j)]
    return [p for p, f in zip(pts, keep) if f]


def simplify_ring(ring, tol):
    pts = ring[:-1]
    if len(pts) < 4: return ring
    far = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)       # split a closed ring at its farthest point
    a = dp(pts[:far + 1], tol); b = dp(pts[far:] + [pts[0]], tol); s = a[:-1] + b[:-1]
    return s + [s[0]] if len(s) >= 3 else []


def area(ring): return abs(sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1))) / 2


def encode(ring):
    q, last, out = [(round(x * 100), round(y * 100)) for x, y in ring[:-1]], None, []
    q = [p for i, p in enumerate(q) if i == 0 or p != q[i - 1]]
    if len(q) < 3: return None
    out = [q[0][0], q[0][1]]
    for i in range(1, len(q)): out += [q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]]
    return out


def main(src):
    feats = json.load(open(src, encoding="utf-8"))["features"]; cs, npts = [], 0
    for iso in KEEP:
        for f in feats:
            p = f["properties"]
            if p.get("ADM0_A3") != iso: continue
            g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]; rings = []
            for poly in polys:
                for k, r in enumerate(poly):
                    xs = [x for x, _ in r]; ys = [y for _, y in r]
                    if max(xs) < BOX[0] or min(xs) > BOX[2] or max(ys) < BOX[1] or min(ys) > BOX[3]: continue
                    c = clip([(x, y) for x, y in r], BOX)
                    if len(c) < 4: continue
                    c = simplify_ring(c, KEEP[iso])
                    if len(c) < 4 or area(c) < MINAREA: continue
                    e = encode(c)
                    if e: rings.append(e); npts += len(e) // 2
            if rings: cs.append([iso, rings])
    out = {"box": list(BOX), "c": cs, "t": [list(t) for t in TOWNS], "r": [[n, [list(c) for c in cand]] for n, cand in RANGES]}
    path = ROOT / "dashboard" / "geo.js"
    path.write_text("window.GEO=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"geo.js: {path.stat().st_size // 1024} KB, {len(cs)} countries, {sum(len(c[1]) for c in cs)} rings, {npts} points")


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
