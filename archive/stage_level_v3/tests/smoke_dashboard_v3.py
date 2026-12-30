"""Browser smoke test of the standalone page (needs playwright and a Chromium build).
Usage: python tests/smoke_dashboard.py [screenshot_dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[1]; H = (R / "dist" / "cycling-performance-explorer.html").as_uri()
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None; errs, reqs, res = [], [], []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); res.append(bool(c))
cnt = lambda pg, sel: pg.evaluate(f"document.querySelectorAll({sel!r}).length")
txt = lambda pg, sel: pg.evaluate(f"(document.querySelector({sel!r})||{{}}).textContent||''")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"]); pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.on("console", lambda m: errs.append(m.text[:160]) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)[:160]))
    pg.on("request", lambda r: reqs.append(r.url[:80]) if not r.url.startswith(("file:", "data:")) else None)
    pg.goto(H); pg.wait_for_timeout(1500)
    ok(not errs, f"no console errors or warnings {errs[:3]}"); ok(not reqs, f"no external requests {reqs[:3]}")
    ok(cnt(pg, "#eys button") == 12, "12 edition buttons"); ok(cnt(pg, "#rb .st") == 21 and cnt(pg, "#rb .rs") == 2, "21 stage tiles and 2 rest-day separators")
    ok(cnt(pg, "#yb .yc") == 21, "21 yellow-jersey cells"); ok(cnt(pg, "#epod .pd") == 3, "podium of three"); ok(cnt(pg, "#mgv circle") == 12, "12 margin dots")
    ok(cnt(pg, "#gcv rect") == 10, "ten classification bars"); ok(cnt(pg, "#jc .jc") == 7, "seven jersey and tally cards")
    pg.click('#eys button:has-text("2016")'); pg.wait_for_timeout(200)
    ok(txt(pg, "#ehero .n") == "Chris Froome" and txt(pg, "#epod .p2 .n") == "Romain Bardet" and txt(pg, "#epod .p3 .n") == "Nairo Quintana", "2016: Froome, Bardet, Quintana")
    pg.click('#eys button:has-text("2015")'); pg.wait_for_timeout(200)
    ok(cnt(pg, "#rb .st.dis") == 4 and cnt(pg, "#rb .rs") == 2, "2015: four disputed terrain labels, two rest days")
    ok(pg.evaluate("[...document.querySelectorAll('#rb .rs')].map(e=>[...e.parentNode.children].indexOf(e))") == [9, 17], "2015 rest days after stages 9 and 16")
    n0 = cnt(pg, "#bar .chip"); pg.evaluate("document.querySelector('#sc circle.pt:not(.sel)').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); pg.wait_for_timeout(200)
    n1 = cnt(pg, "#bar .chip"); ok(n1 == n0 + 1, f"selecting a rider adds a chip ({n0} -> {n1})")
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(200); ok(cnt(pg, "#bar .chip") == n0, "Ctrl+Z undoes the selection")
    pg.click("#bar .clr"); pg.wait_for_timeout(200); ok(cnt(pg, "#bar .chip") == 0, "Clear all empties the selection")
    pg.click("#bar .undo"); pg.wait_for_timeout(200); ok(cnt(pg, "#bar .chip") == n0, "Undo restores it")
    ok(pg.evaluate("[...document.fonts].some(f=>f.family.includes('Barlow Condensed')&&f.status==='loaded')"), "Barlow Condensed loaded from the inlined data URI")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "no horizontal scroll at 1440 px")
    if out:
        out.mkdir(parents=True, exist_ok=True); pg.click('#eys button:has-text("2026")'); pg.wait_for_timeout(300); pg.screenshot(path=str(out / "desk_full.png"), full_page=True)
        pg.set_viewport_size({"width": 390, "height": 800}); pg.wait_for_timeout(300); ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), "no horizontal scroll at 390 px")
        pg.screenshot(path=str(out / "mob_full.png"), full_page=True)
    b.close()
print(f"{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
