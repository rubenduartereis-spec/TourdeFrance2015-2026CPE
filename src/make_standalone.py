"""Hardened single-file build -> dist/cycling-performance-explorer.html
No external requests: D3 (ISC), the data, the base map (Natural Earth, public domain) and the Barlow / Barlow Condensed fonts (SIL OFL, subset to Latin) are inlined; CSP with SHA-256 script hashes; no referrer."""
import base64, hashlib, re
from pathlib import Path
R = Path(__file__).resolve().parents[1]; D = R / "dashboard"


def fonts():
    css = ""
    for f in sorted((D / "fonts").glob("*.woff")):
        fam, w = f.stem.rsplit("-", 1); fam = fam.replace("-", " ").title()          # barlow-condensed-700 -> "Barlow Condensed", 700
        css += f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:normal;font-display:swap;src:url(data:font/woff;base64,{base64.b64encode(f.read_bytes()).decode()}) format("woff")}}\n'
    return f"<style>{css}</style>" if css else ""


h = (D / "index.html").read_text(encoding="utf-8"); d3 = (D / "lib/d3.v7.min.js").read_text(encoding="utf-8"); data = (D / "data.js").read_text(encoding="utf-8"); geo = (D / "geo.js").read_text(encoding="utf-8")
assert all("</script" not in t.lower() for t in (d3, data, geo))
h = h.replace('<script src="lib/d3.v7.min.js"></script>', "<script>" + d3 + "</script>").replace('<script src="data.js"></script>', "<script>" + data + "</script>").replace('<script src="geo.js"></script>', "<script>" + geo + "</script>").replace("<!--FONTS-->", fonts())
hs = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(m.encode("utf-8")).digest()).decode() + "'" for m in re.findall(r"<script>(.*?)</script>", h, re.S))
csp = f"default-src 'none'; script-src {hs}; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
h = h.replace("<title>", f'<meta http-equiv="Content-Security-Policy" content="{csp}">\n<meta name="referrer" content="no-referrer">\n<title>', 1)
assert "googleapis" not in h and "cdnjs" not in h and not re.search(r"<script[^>]+src=", h), "every script must be inlined"
out = R / "dist"; out.mkdir(exist_ok=True); (out / "cycling-performance-explorer.html").write_text(h, encoding="utf-8"); print("wrote", out / "cycling-performance-explorer.html", len(h) // 1024, "KB")
