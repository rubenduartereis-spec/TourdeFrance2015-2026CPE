"""Package the project into a deterministic .zip with a SHA-256 manifest, then verify it by extracting it.

Usage   python3 -I tools/package_release.py <name>.zip [--root DIR] [--out DIR] [--public]
        python3 -I tools/package_release.py --check [--root DIR]      (only the private-terms check of the public file set)
Modes   default    WORKING CHECKPOINT: everything, including the private raw tables, so another chat can pick the work up. Keep it private.
        --public   PUBLIC REPOSITORY: also leaves out everything listed in .gitignore (raw per-stage tables, local imports, private notes).
Always excluded: __pycache__, *.pyc, .git, node_modules, release/, files over 25 MB.
Public mode also refuses to build when a term listed in private/banned_terms.txt (one case-insensitive regular expression per line; that file is private
and git-ignored) appears in a file that would be published.
SHA256SUMS.txt is written at the project root, included in the zip and checked again after extraction."""
import argparse, hashlib, os, re, sys, tempfile, zipfile
from pathlib import Path

EXCL_DIRS = {"__pycache__", ".git", "node_modules", ".pytest_cache", "release"}
EXCL_EXT = {".pyc"}
MAX = 25 * 1024 * 1024
FIXED_TIME = (2026, 12, 9, 0, 0, 0)   # fixed timestamp -> reproducible zip
TEXT_EXT = {".md", ".py", ".html", ".js", ".css", ".csv", ".txt", ".json", ".svg", ".yml", ".yaml", ".toml"}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def rules(root):
    """Simple .gitignore patterns: 'dir/' (that directory, anywhere if it has no slash inside) or an exact path."""
    g = Path(root) / ".gitignore"
    return [l.strip() for l in g.read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")] if g.exists() else []

def ignored(rel, rs):
    parts = rel.split("/")
    for r in rs:
        if r.endswith("/"):
            d = r.rstrip("/")
            if rel.startswith(d + "/") or ("/" not in d and d in parts[:-1]): return True
        elif rel == r or rel.startswith(r + "/"): return True
    return False

def collect(root, public):
    root = Path(root).resolve(); rs = rules(root) if public else []; files = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in EXCL_DIRS)
        for f in sorted(fn):
            p = Path(dp) / f; rel = p.relative_to(root).as_posix()
            if p.suffix in EXCL_EXT or f == "SHA256SUMS.txt" or p.stat().st_size > MAX or ignored(rel, rs): continue
            files.append(p)
    return files

def banned_hits(root, files):
    """Terms of private/banned_terms.txt (case-insensitive regular expressions) found in files that would be published."""
    bt = Path(root).resolve() / "private/banned_terms.txt"
    if not bt.exists(): return []
    terms = [re.compile(l.strip(), re.I) for l in bt.read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    hits = []
    for p in files:
        if p.suffix not in TEXT_EXT and p.name != "LICENSE": continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        for rx in terms:
            m = rx.search(t)
            if m: hits.append((p.relative_to(Path(root).resolve()).as_posix(), rx.pattern, t[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")))
    return hits

def package(name, root, out=None, public=False):
    root = Path(root).resolve(); out = Path(out or root / "release"); out.mkdir(parents=True, exist_ok=True); files = collect(root, public)
    if public:
        hits = banned_hits(root, files)
        for h in hits: print("PRIVATE TERM IN A PUBLIC FILE:", *h)
        if hits: return None, len(hits)
    (root / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.relative_to(root).as_posix()}\n" for p in files), encoding="utf-8"); files.append(root / "SHA256SUMS.txt")
    top = Path(name).stem; zp = out / name
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(files, key=lambda x: x.relative_to(root).as_posix()):
            zi = zipfile.ZipInfo(f"{top}/{p.relative_to(root).as_posix()}", FIXED_TIME); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes())
    bad = 0
    with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(zp) as z:                    # verification: extract and compare with the manifest
        z.extractall(t); base = Path(t) / top
        for line in (base / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
            h, rel = line.split("  ", 1)
            if sha(base / rel) != h: bad += 1; print("DIFFERENT:", rel)
    print(f"{zp}  {zp.stat().st_size / 1e6:.2f} MB  files={len(files)}  mode={'public' if public else 'checkpoint'}  sha256(zip)={sha(zp)}  verification_failures={bad}")
    return zp, bad

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("name", nargs="?"); ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--out", default=None); ap.add_argument("--public", action="store_true"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    if a.check:
        hs = banned_hits(a.root, collect(a.root, True))
        for h in hs: print("PRIVATE TERM IN A PUBLIC FILE:", *h)
        print(f"public file set checked: {len(hs)} hits"); sys.exit(1 if hs else 0)
    if not a.name: ap.error("a zip name is required (or use --check)")
    sys.exit(1 if package(a.name, a.root, a.out, a.public)[1] else 0)
