"""Regenerate the README screenshots and the social preview image from the built page (docs/img/*.png). Needs Playwright with Chromium and Pillow.

    python tools/make_screenshots.py            (build first: python src/make_standalone.py)

The page is opened from the local file; nothing is fetched. The images show public results only. Run it again after any visual change,
because the screenshots are not rebuilt by the tests."""
import io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[1]; PAGE = R / "dist/cycling-performance-explorer.html"; OUT = R / "docs/img"


def save(png, name):
    """Full-colour PNG. A 160-colour palette was tried to save space, but the small saturated areas (the green and red jersey swatches, the
    red polka dots) were merged into the dark blues and came out as dull teal and khaki, so the images no longer matched the page."""
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im.save(OUT / name, optimize=True); print(f"{name}: {im.size[0]}x{im.size[1]}, {(OUT / name).stat().st_size / 1024:.0f} KB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg.goto(PAGE.as_uri()); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('header').style.position = 'static'")          # the sticky header would repeat inside a tall capture
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": 0, "width": 1440, "height": 1500}), "overview-1440.png")
        pg.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar"); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)      # a view restored from the address
        pg.evaluate("document.querySelector('header').style.position = 'static'")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": 0, "width": 1440, "height": 1500}), "selection-1440.png")
        pg.goto(PAGE.as_uri()); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('header').style.position = 'static'")
        y = pg.evaluate("document.querySelector('#hml').getBoundingClientRect().top + scrollY - 68")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": y, "width": 1440, "height": 760}), "riders-heatmap-1440.png")
        y = pg.evaluate("document.querySelector('#strip').getBoundingClientRect().top + scrollY - 20")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": y, "width": 1440, "height": 760}), "stage-strip-1440.png")
        pg.click('.tab[data-y="2022"]'); pg.wait_for_timeout(400)                                    # Copenhagen to Paris: the widest Grand Depart
        y, hh = pg.evaluate("[document.querySelector('#map').getBoundingClientRect().top + scrollY - 16, document.querySelector('#map').getBoundingClientRect().height + 32]")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": y, "width": 1440, "height": hh}), "route-map-1440.png")
        pg.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar"); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)      # the cross-edition panels with two riders pinned
        pg.evaluate("document.querySelector('header').style.position = 'static'")
        y, hh = pg.evaluate("[document.querySelector('#cp').getBoundingClientRect().top + scrollY - 16, document.querySelector('#spx').getBoundingClientRect().bottom - document.querySelector('#cp').getBoundingClientRect().top + 32]")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": y, "width": 1440, "height": hh}), "across-1440.png")
        pg.close()
        pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pg.goto(PAGE.as_uri()); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('header').style.position = 'static'")
        save(pg.screenshot(full_page=True, clip={"x": 0, "y": 0, "width": 390, "height": 1500}), "mobile-390.png")
        pg.close()
        pg = b.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=1)               # the repository's social preview (GitHub asks for 1280 x 640 px)
        pg.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar"); pg.wait_for_selector(".kpi"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        save(pg.screenshot(), "social-preview-1280x640.png")
        b.close()


if __name__ == "__main__":
    main()
