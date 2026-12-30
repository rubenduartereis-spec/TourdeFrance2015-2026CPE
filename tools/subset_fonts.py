"""Rebuild the self-hosted web fonts in dashboard/fonts from the original OFL files.

The dashboard uses Barlow (text) and Barlow Condensed (headlines), both SIL Open Font Licence 1.1, from the Google Fonts repository.
The originals are cut down to the characters the page can show (Basic Latin, Latin-1, Latin Extended-A/B, typographic punctuation) and written as WOFF,
about 22 KB each, so the standalone page needs no font service and no network request.

    python tools/subset_fonts.py [--src DIR] [--out DIR]     DIR holds the six TTF files (default: downloaded from github.com/google/fonts)
Needs: fonttools (pip install fonttools). The licence text ships next to the fonts (dashboard/fonts/OFL-Barlow.txt)."""
import argparse, hashlib, sys, urllib.request
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "dashboard" / "fonts"
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
# (source file, output name, SHA-256 of the original TTF used for the published build)
FONTS = [("barlow/Barlow-Regular.ttf", "barlow-400", "95aa02c7c43096e0dd44d787ba6216864a67157e402adab59b35572e0c1577ea"),
         ("barlow/Barlow-Medium.ttf", "barlow-500", "f8906f762cb73dca441da034bc363b2d8e2e68bc10d5c05e58717646c20cc4b4"),
         ("barlow/Barlow-SemiBold.ttf", "barlow-600", "86577cb32f8abe3673db53ca0f4221e6856751a4f6730c867e00f720f8bb1fc5"),
         ("barlowcondensed/BarlowCondensed-SemiBold.ttf", "barlow-condensed-600", "7b619d14bc2327509a9ef32b0890f709626f7ecc9ff61191c2a4314c5499d2d9"),
         ("barlowcondensed/BarlowCondensed-Bold.ttf", "barlow-condensed-700", "e476562ec9c1e16cf16475895b511f08c804f438cc9a9f80a44ea50a0eeb5b65"),
         ("barlowcondensed/BarlowCondensed-ExtraBold.ttf", "barlow-condensed-800", "724c9c25952d5f4a2d87185d9767aa006144c5f0d944dc05bf7d5d603551c260")]
# Basic Latin, Latin-1 Supplement, Latin Extended-A and -B (riders' names and places) plus the typographic characters the page can print:
# hyphen, en and em dash, quotation marks, dagger, bullet, ellipsis, per mille, prime and double prime (time notation 6' 26"), guillemets,
# fraction slash, euro, trade mark, minus, division slash, almost equal, less-than-or-equal and greater-than-or-equal
EXTRA = [0x2010, 0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2020, 0x2021, 0x2022, 0x2026, 0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC, 0x2122, 0x2212, 0x2215, 0x2248, 0x2264, 0x2265]
UNICODES = list(range(0x20, 0x7F)) + list(range(0xA0, 0x250)) + EXTRA


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--src", type=Path, help="folder with the six original TTF files"); ap.add_argument("--out", type=Path, default=OUT, help="output folder (default: dashboard/fonts)"); a = ap.parse_args()
    out = a.out; out.mkdir(parents=True, exist_ok=True); bad = 0
    for rel, name, sha in FONTS:
        fn = Path(rel).name
        if a.src: raw = (a.src / fn).read_bytes()
        else:
            with urllib.request.urlopen(BASE + rel, timeout=60) as r: raw = r.read()
        got = hashlib.sha256(raw).hexdigest()
        if got != sha: bad += 1; print(f"WARNING {fn}: SHA-256 differs from the published build ({got[:12]} instead of {sha[:12]}); the upstream file has changed")
        tmp = out / (name + ".src.ttf"); tmp.write_bytes(raw)
        opt = subset.Options(); opt.flavor = "woff"; opt.hinting = False; opt.recalc_timestamp = False       # no hinting instructions: screens render text with their own rasteriser
        font = TTFont(tmp, recalcTimestamp=False); sub = subset.Subsetter(opt); sub.populate(unicodes=UNICODES); sub.subset(font); font.flavor = "woff"; font.save(out / (name + ".woff")); tmp.unlink()
        print(f"{name}.woff  {(out / (name + '.woff')).stat().st_size / 1024:.1f} KB  {len(font.getBestCmap())} characters")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
