"""Browser checks for the standalone page (Playwright + Chromium).   Run: python tests/smoke_dashboard.py [screenshots_dir]
Needs dist/cycling-performance-explorer.html (src/make_standalone.py). Skipped, not failed, when Playwright is not installed.

1 load: no console errors, no external requests, self-hosted fonts
2 uniformity: every edition renders the same widgets, with the same structure and no placeholder text; every rider card and heatmap row has the same structure
3 interaction: pin / unpin, Undo, Clear all, per-panel Reset, filters, focus buttons, jersey toggle, chart clicks, keyboard, hover highlight, tooltip
4 layout and accessibility at 390, 768 and 1440 px: no horizontal scroll, text >= 12 px, WCAG AA contrast, targets >= 24 px, focus ring, landmarks
3a finder, team multi-select, chips with ×, two groups of panels, display names (D-43 to D-47)
3c expected interactions (docs/INTERACTIONS.md, D-51 to D-59): the view in the address, Copy link, sort, Redo, selected riders under the pager, every finisher as a table, touch inspection, label collisions,
   pages of ten (classification and rider list, panels that keep their size), the Field spread chart by keyboard, notes on demand and the text budget
3b keyboard and feedback: Esc / Ctrl+Z, arrow keys on the tabs, find-and-pin, tooltips at the window edge, honest empty states, time zones
4b more screens: 1280 to 2560 px wide, classic scrollbars, constant selection bar, focus never hidden under the sticky bars (WCAG 2.2, 2.4.11)
route map (in 2 and 3): 21 markers, lines and rows in all 12 editions, geometry and labels, scale bar, hover / focus linking, pinning, terrain focus"""
import io, json, math, re, sys
from pathlib import Path
try: from playwright.sync_api import sync_playwright
except ImportError: print("SKIP browser checks: Playwright is not installed"); sys.exit(0)
R = Path(__file__).resolve().parents[1]; PAGE = R / "dist/cycling-performance-explorer.html"
if not PAGE.exists(): print("SKIP browser checks: build dist/ with src/make_standalone.py"); sys.exit(0)
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
try: from PIL import Image; import numpy as np
except ImportError: Image = None
res = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); res.append(bool(c))

def pixel_contrast(page, items):
    """Contrast of text drawn over gradients, measured on the real pixels behind it: the page is drawn once with all text hidden, and the
    central 40 % band of every text rectangle (where the glyphs are; neighbours' decorations are excluded) is compared with the text colour."""
    page.add_style_tag(content="*{color:transparent!important;-webkit-text-fill-color:transparent!important;-webkit-text-stroke:0!important;text-shadow:none!important}svg text{fill:transparent!important}"); page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)     # a reload restores the old scroll position; sticky bars would then cover the text
    W, H = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]"); tiles = []
    for y in range(0, H, 3000): tiles.append((y, np.asarray(Image.open(io.BytesIO(page.screenshot(clip={"x": 0, "y": y, "width": W, "height": min(3000, H - y)}, full_page=True))).convert("RGB"))))
    lm = lambda a: np.where(a <= .03928, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); low = []
    for it in items:
        worst = 99.0; at = None
        for x, y, w, h in it["rects"]:
            x0, x1, y0, y1 = max(0, int(x) + 1), min(W, int(x + w) - 1), int(y + .3 * h), max(int(y + .3 * h) + 2, int(y + .7 * h))
            for ty, arr in tiles:
                a0, a1 = max(y0, ty), min(y1, ty + arr.shape[0])
                if a1 - a0 < 1 or x1 - x0 < 1: continue
                im = arr[a0 - ty:a1 - ty, x0:x1].reshape(-1, 3) / 255.0; fg = np.array(it["fg"]) / 255.0; eff = fg * it["a"] + im * (1 - it["a"]); u, v = lm(eff), lm(im)
                rr = (np.maximum(u, v) + .05) / (np.minimum(u, v) + .05); k = int(rr.argmin())
                if rr[k] < worst: worst = float(rr[k]); at = (x0, a0, [int(c) for c in (im[k] * 255).round()])
        if worst < it["need"]: low.append({"t": it["t"], "r": round(worst, 2), "need": it["need"], "px": it["px"], "tag": it["tag"], "cls": it["cls"], "at": at})
    return low

SIG = r"""() => { const c = s => document.querySelectorAll(s).length, t = s => [...document.querySelectorAll(s)].map(e => e.textContent.trim());
  return {tab: c('.tab'), tabOn: c('.tab[aria-pressed="true"]'), kpi: c('.kpi'), kpiLabels: [...document.querySelectorAll('.kpi i')].map(e => e.textContent.trim()).join('|'),
    kpiEmpty: [...document.querySelectorAll('.kpi b')].filter(b => !b.textContent.trim()).length, pb: c('.pb'), jc: c('.jc'), gcr: c('.gcr'), lr: c('.lr'),
    st: c('.st:not(.rs)'), rs: c('.st.rs'), jb: c('.st .jb'), tw: c('.tw'), twLabels: t('.tw .th').map(x => x.replace(/\d+$/, '').trim()).join('|'), tg: c('.tg'),
    mixg: c('#mixc g[data-y]'), mixRects: c('#mixc g[data-y] rect[data-tip]') > 0, cmp: c('#cmpg .mini'), spark: [...document.querySelectorAll('#cmpg .mini')].map(m => m.querySelectorAll('circle').length).join(','),
    gapSvg: c('#gap svg'), gapPath: c('#gap svg path') > 0, linesSvg: c('#lines svg'), h2: t('h2').map(x => x.replace(/\s*\d{4}$/, '')).join('|'), h1: c('h1'), cards: c('#cards .rc'), hmRows: c('#hm .hr:not(.hh)'), lg: c('.lg'),
    bandEmpty: [...document.querySelectorAll('.st .jb')].filter(e => !e.textContent.trim()).length, nameEmpty: [...document.querySelectorAll('.st .sw2')].filter(e => !e.textContent.trim()).length,
    tr: c('.tr'), wb: c('.wb'), tn: c('.tr .tn')}}"""
WINS = r"""() => { const out = []; let cur = null;
  for (const el of document.querySelectorAll('#wins .body > *')) { if (el.tagName === 'H3') { cur = {h: el.textContent.trim(), rows: [], note: ''}; out.push(cur) }
    else if (cur && el.classList.contains('wb')) { if (el.classList.contains('wm')) cur.note = el.textContent.trim(); else cur.rows.push([el.children[0].textContent.trim(), +el.children[2].textContent]) } }
  return out }"""
JUNK = r"\b(NaN|undefined|null|Infinity)\b|\[object|\bNaN%|\+-|--\d"
CONTRAST = r"""() => {
  const num = s => s.split(/[ ,/]+/).filter(Boolean).map(Number);
  const parse = c => { let m = c.match(/^rgba?\(([^)]+)\)/); if (m) { const p = num(m[1]); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; }
    m = c.match(/^color\(srgb ([^)]+)\)/); if (m) { const p = num(m[1]); return {r: p[0] * 255, g: p[1] * 255, b: p[2] * 255, a: p.length > 3 ? p[3] : 1}; } return null; };
  const over = (f, b) => ({r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1});
  const lum = c => { const l = [c.r, c.g, c.b].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4) }); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2] };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05) };
  const base = el => { let layers = [], grad = false; for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const cs = getComputedStyle(n);
      if (/gradient|url\(/.test(cs.backgroundImage)) grad = true; const c = parse(cs.backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break } }
    let b = {r: 7, g: 8, b: 13, a: 1}; if (layers.length) { b = layers[layers.length - 1]; if (b.a < 1) b = over(b, {r: 7, g: 8, b: 13, a: 1}); for (let i = layers.length - 2; i >= 0; i--) b = over(layers[i], b) }
    return {b, grad} };
  const hidden = el => { for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const cs = getComputedStyle(n); if (n.getAttribute('aria-hidden') === 'true' || cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return true } return false };
  const opac = el => { let o = 1; for (let n = el; n && n.nodeType === 1; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o };
  const clipBox = el => { let l = -1e9, r = 1e9; for (let n = el; n && n !== document.body; n = n.parentElement) { const o = getComputedStyle(n).overflowX; if (o !== 'visible') { const b = n.getBoundingClientRect(); l = Math.max(l, b.left); r = Math.min(r, b.right) } } return [l, r] };
  const rects = el => { const out = [], [cl, cr] = clipBox(el); for (const c of el.childNodes) if (c.nodeType === 3 && c.textContent.trim()) { const r = document.createRange(); r.selectNodeContents(c); for (const q of r.getClientRects()) { const l = Math.max(q.left, cl), rr = Math.min(q.right, cr); if (rr - l > 1 && q.height > 1) out.push([l + scrollX, q.top + scrollY, rr - l, q.height]) } } return out };
  const out = [], pix = [], seen = new Set(); let n = 0, skipped = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (![...el.childNodes].some(c => c.nodeType === 3 && c.textContent.trim())) continue; if (['SCRIPT', 'STYLE', 'TITLE'].includes(el.tagName) || hidden(el) || el.closest('#tip')) continue;
    if (el.matches(':disabled') || el.closest(':disabled')) { skipped++; continue }
    const cs = getComputedStyle(el), svg = el instanceof SVGElement; const fg = parse(svg ? cs.fill : cs.color); if (!fg) { skipped++; continue }
    const bs = base(svg ? el.closest('svg').parentElement : el), op = opac(el) * fg.a, px = parseFloat(cs.fontSize) * (svg && el.getScreenCTM ? el.getScreenCTM().a : 1);
    const large = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700), need = large ? 3 : 4.5, label = el.textContent.trim().slice(0, 40); n++;
    if (bs.grad) { pix.push({t: label, rects: rects(el), fg: [fg.r, fg.g, fg.b], a: op, need, px: +px.toFixed(1), tag: el.tagName.toLowerCase(), cls: String(el.getAttribute('class') || '')}); continue }
    const r = ratio(over({...fg, a: op}, bs.b), bs.b); if (r < need) { const k = label + '|' + cs.color; if (!seen.has(k)) { seen.add(k); out.push({t: label, r: +r.toFixed(2), need, px: +px.toFixed(1), tag: el.tagName.toLowerCase(), cls: String(el.getAttribute('class') || '')}) } }
  } return {n, skipped, low: out, pix} }"""
SMALL = r"""() => { const out = [], hid = el => { for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const cs = getComputedStyle(n); if (n.getAttribute('aria-hidden') === 'true' || cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return true } return false };
  for (const el of document.querySelectorAll('body *')) { if (![...el.childNodes].some(c => c.nodeType === 3 && c.textContent.trim()) || hid(el) || ['SCRIPT', 'STYLE'].includes(el.tagName) || el.closest('#tip')) continue;
    const cs = getComputedStyle(el), px = parseFloat(cs.fontSize) * (el instanceof SVGElement && el.getScreenCTM ? el.getScreenCTM().a : 1); if (px < 11.95) out.push(el.textContent.trim().slice(0, 30) + ' ' + px.toFixed(1) + 'px') } return out }"""
TARGETS = r"""() => { const out = [], hid = el => { for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const cs = getComputedStyle(n); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return true } return false };
  const els = [...document.querySelectorAll('button, select, input, a[href], [role="button"], [tabindex="0"], [data-r], [data-y], [data-tm]')].filter(e => !hid(e) && !e.disabled && !(e instanceof SVGElement && e.getAttribute('role') !== 'button' && !e.hasAttribute('tabindex')));
  for (const el of els) { const r = el.getBoundingClientRect(); if (r.width < 23.5 || r.height < 23.5) out.push((el.tagName.toLowerCase() + '.' + (el.getAttribute('class') || '') + ' ' + (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 24) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))) } return out }"""
OVERFLOW = r"""() => { const w = document.documentElement.clientWidth, out = []; for (const el of document.querySelectorAll('body *')) { const r = el.getBoundingClientRect(); if (r.width && r.right > w + 1.5) {
    let n = el.parentElement, scr = false; for (; n && n !== document.body; n = n.parentElement) { const o = getComputedStyle(n).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') { scr = true; break } } if (!scr) out.push(el.tagName.toLowerCase() + '.' + (el.getAttribute('class') || '') + ' right=' + Math.round(r.right)) } }
  return {sw: document.documentElement.scrollWidth, cw: w, bsw: document.body.scrollWidth, out: out.slice(0, 5)} }"""

MAPCHK = r"""() => {
  const y = S.y, e = E[y], W = MP.w, H = MP.h, rm = MP.rm, q = s => [...document.querySelectorAll(s)], svg = document.querySelector('#mapv svg'), txt = h => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent };
  const mk = q('#mapv .stg.mk'), ln = q('#mapv .stg.ln'), rows = q('#mpl .mpr'), st = e.st, out = {y}, want = Array.from({length: 21}, (_, i) => i + 1).join();
  out.n = [mk.length, ln.length, rows.length, MP.st.length];
  out.order = [rows, mk, ln].every(l => l.map(g => +g.dataset.s).join() === want);
  out.num = mk.every((g, i) => g.querySelector('text').textContent === String(i + 1));
  out.terr = st.every((r, i) => [mk, ln, rows].every(l => l[i] && l[i].classList.contains('t' + r[1])));
  const circ = st.filter(r => r[10] === r[11]).length; out.shape = [q('#mapv .stg.ln line.l').length, 21 - circ, q('#mapv .stg.ln circle.l').length, circ];
  out.label = svg.getAttribute('role') === 'img' && ['' + y, D.PL[st[0][10]], D.PL[st[20][11]]].every(s => svg.getAttribute('aria-label').includes(s));
  out.tips = st.every((r, i) => { const t = txt(mk[i].dataset.tip), u = txt(ln[i].dataset.tip), a = rows[i].getAttribute('aria-label') || '', rt = rows[i].textContent;
    return t === u && t.includes('Stage ' + (i + 1)) && t.includes(D.PL[r[11]]) && t.includes(r[9] + ' km') && t.includes(TL[r[1]]) && !/undefined|NaN|null/.test(t + a)
      && (r[2] >= 0 ? t.includes(R[r[2]]) : r[1] === 4 ? t.includes(D.TN[r[3]]) : t.includes('No stage winner')) && a.includes('Stage ' + (i + 1)) && a.includes(D.PL[r[11]])
      && (r[10] === r[11] ? t.includes('(circuit)') && rt.includes('(circuit)') : t.includes(D.PL[r[10]]) && rt.includes(D.PL[r[10]]) && rt.includes(D.PL[r[11]])) && rt.includes(nf(Math.round(r[9])) + ' km') });
  const cx = g => +g.querySelector('.dsk').getAttribute('cx'), cy = g => +g.querySelector('.dsk').getAttribute('cy'); let gap = 1e9;
  for (let i = 0; i < mk.length; i++) for (let j = i + 1; j < mk.length; j++) gap = Math.min(gap, Math.hypot(cx(mk[i]) - cx(mk[j]), cy(mk[i]) - cy(mk[j])));
  out.gap = gap; out.minGap = 2 * rm; out.inside = mk.every(g => cx(g) >= rm && cx(g) <= W - rm && cy(g) >= rm && cy(g) <= H - rm);
  out.lead = [MP.st.filter(d => d.mv).length, q('#mapv circle.an').length, Math.max(0, ...MP.st.map(d => Math.hypot(d.mx - d.x, d.my - d.y)))];
  const bx = GEO.box; out.box = [[0, 0], [W, 0], [0, H], [W, H]].map(p => MP.pj.invert(p)).every(([lo, la]) => lo >= bx[0] && lo <= bx[2] && la >= bx[1] && la <= bx[3]);
  const loc = (lo, la) => { const a = MP.pj([lo, la - .5]), b = MP.pj([lo, la + .5]); return Math.hypot(a[0] - b[0], a[1] - b[1]) / 111.19 };
  const pts = st.flatMap(r => [D.PC[r[10]], D.PC[r[11]]]), la = d3.extent(pts, p => p[0]), lo = d3.extent(pts, p => p[1]), k0 = loc((lo[0] + lo[1]) / 2, (la[0] + la[1]) / 2);
  const sb = document.querySelector('#mapv .mpsb path').getAttribute('d'), bp = +sb.match(/H([\d.]+)V/)[1], bk = +document.querySelector('#mapv .mpsb text').textContent.replace(' km', '');
  out.scale = [bp / (bk * k0), Math.max(...pts.map(p => Math.abs(loc(p[1], p[0]) / k0 - 1)))];
  const lb = q('#mapv .mplb text').map(t => t.getBBox()), hit = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height, mb = MP.st.map(d => ({x: d.mx - rm, y: d.my - rm, width: 2 * rm, height: 2 * rm}));
  out.lab = [lb.length, lb.filter((a, i) => mb.some(m => hit(a, m)) || lb.some((b, j) => j > i && hit(a, b)) || a.x < 0 || a.y < 0 || a.x + a.width > W || a.y + a.height > H).length];
  const ps = q('#mapv svg > g:first-of-type path'); out.base = ps.length; out.fra = ps.filter(p => p.getAttribute('fill') === '#262F4B').length;
  return out }"""
HOVER = r"""() => { const hs = [...document.querySelectorAll('.hs')]; return {n: hs.length, where: hs.map(e => e.closest('#strip') ? '#strip' : e.closest('#mpl') ? '#mpl' : e.closest('#mapv') ? '#mapv' : '?').sort().join(','), ov: document.querySelector('#mpo').children.length, tip: document.querySelector('#tip').style.opacity, text: document.querySelector('#tip').innerText.slice(0, 40)} }"""

BAR = r"""() => { const m = () => { const r = s => document.querySelector(s).getBoundingClientRect(), c = document.querySelector('#sbc'); return [Math.round(r('#top').height), Math.round(r('.selbar').height), Math.round(r('#hero').top + scrollY), c.scrollHeight <= c.clientHeight + 1] };
  const ids = [...document.querySelectorAll('[data-r]:not(button)')].map(e => +e.dataset.r).filter((v, i, a) => a.indexOf(v) === i).slice(0, 6), out = [m()];
  ids.forEach(id => { document.querySelector(`[data-r="${id}"]:not(button)`).click(); out.push(m()) }); set(() => { S.tm = [...used].slice(0, 2); S.tf = 2 }); out.push(m()); return out }"""
MAPV = r"""(() => { const a = document.querySelector('#mapv').getBoundingClientRect(), b = document.querySelector('#mpl').getBoundingClientRect(), v = document.querySelector('#mapv svg'); return {side: b.left >= a.right - 1, below: b.top >= a.bottom - 1, sw: v.getBoundingClientRect().width, aw: a.width, sc: v.getScreenCTM().a} })()"""
SWEEP = r"""() => { const a = document.activeElement; if (a.closest('#top, .selbar')) return null; const bar = document.querySelector('.selbar'), chrome = getComputedStyle(bar).position === 'sticky' ? bar.getBoundingClientRect().bottom : document.querySelector('#top').getBoundingClientRect().bottom, r = a.getBoundingClientRect(); return [a.id || a.className.toString().slice(0, 16), Math.round(r.top), Math.round(chrome)] }"""
CHARTS = r"""() => { const bad = []; document.querySelectorAll('.card svg:not([aria-hidden="true"])').forEach(v => { const p = v.parentElement.getBoundingClientRect(), r = v.getBoundingClientRect(); if (r.right > p.right + 1 || r.left < p.left - 1) bad.push([(v.closest('section') || {}).id, Math.round(r.right - p.right)]) }); return bad }"""
def sweep(page, steps=70):
    """Walk backwards through the page with Shift+Tab and report every focused element that ends up under the sticky bars."""
    page.evaluate("() => { const f = [...document.querySelectorAll('button, input, select, summary, [tabindex=\"0\"]')].filter(e => e.offsetParent !== null && !e.closest('#top, .selbar')); f[f.length - 1].focus() }"); bad = []
    for _ in range(steps):
        page.keyboard.press("Shift+Tab"); r = page.evaluate(SWEEP)
        if r is None: break
        if r[1] < r[2] - 1: bad.append(r)
    return bad
with sync_playwright() as pw:
    br = pw.chromium.launch(); ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, permissions=["clipboard-read", "clipboard-write"]); page = ctx.new_page()
    errs, reqs, downloads = [], [], []
    page.on("download", lambda d: downloads.append(d.suggested_filename))
    page.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None); page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("request", lambda r: reqs.append(r.url) if not r.url.startswith(("file:", "data:", "blob:", "about:")) else None)
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    ok(not errs and not reqs, f"load: no console errors or warnings, no network request ({errs[:2]} {reqs[:2]})")
    fonts = page.evaluate("[...document.fonts].map(f => [f.family, f.weight, f.status])")
    ok(len(fonts) == 6 and all(s == "loaded" for _, _, s in fonts) and page.evaluate("getComputedStyle(document.body).fontFamily").startswith("Barlow"), f"load: six self-hosted font faces loaded {[f for f in fonts if f[2] != 'loaded']}")
    ok(page.evaluate("document.documentElement.lang").startswith("en") and bool(page.title().strip()) and page.evaluate("document.querySelectorAll('header, main, footer').length") >= 3 and page.evaluate("document.querySelectorAll('h1').length") == 1, "load: lang, title, header/main/footer landmarks and a single h1")
    ok(page.evaluate("(() => { const ids = [...document.querySelectorAll('[id]')].map(e => e.id); return ids.length === new Set(ids).size })()"), "load: no duplicate element ids")
    D = page.evaluate("TDF"); YRS = D["y"]; E = D["E"]

    # ---- 2. uniformity across the 12 editions
    sigs = {}; junk = []; tips = []; wl = {}
    for y in YRS:
        page.evaluate(f"document.querySelector('.tab[data-y=\"{y}\"]').click()"); assert page.evaluate("S.y") == y
        sigs[y] = page.evaluate(SIG); wl[y] = page.evaluate(WINS); body = page.evaluate("document.body.innerText"); m = re.search(JUNK, body)
        if m: junk.append((y, m[0]))
        bad = page.evaluate("[...document.querySelectorAll('[data-tip],[aria-label]')].map(e => (e.dataset.tip || '') + ' ' + (e.getAttribute('aria-label') || '')).filter(s => /undefined|NaN|\\[object|null\\b/.test(s)).length")
        if bad: tips.append((y, bad))
    ref = sigs[YRS[0]]; var = ("tr", "tn", "wb")
    diff = {y: [k for k in ref if k not in var and sigs[y][k] != ref[k]] for y in YRS}
    ok(not any(diff.values()), f"uniformity: all 12 editions render identical widgets and structure (tabs, 10 KPIs, podium, 5 jerseys, 10-row classification, 21 stages, 2 rest days, 5 terrain groups, 12 course bars, 6 x 12 sparklines) {({y: d for y, d in diff.items() if d})}")
    ok(ref["tab"] == 12 and ref["tabOn"] == 1 and ref["kpi"] == 10 and ref["pb"] == 3 and ref["jc"] == 5 and ref["gcr"] == 10 and ref["lr"] == 1 and ref["st"] == 21 and ref["rs"] == 2 and ref["jb"] == 21 and ref["tw"] == 5 and ref["mixg"] == 12 and ref["spark"] == "12,12,12,12,12,12" and ref["h1"] == 1, "uniformity: expected counts in every edition")
    ok(all(s["kpiEmpty"] == 0 and s["nameEmpty"] == 0 and s["bandEmpty"] == 0 for s in sigs.values()), "uniformity: no empty KPI, stage name or jersey band in any edition")
    ok(all(sigs[y]["tr"] == E[str(y)]["nt"] == len(E[str(y)]["tb"]) for y in YRS), "uniformity: one team row per team at the start in every edition")

    def tal(vals):  # counts, most first; equal totals stay in order of the first win (stable sort)
        d = {}
        for v in vals:
            if v >= 0: d[v] = d.get(v, 0) + 1
        return sorted(d.items(), key=lambda kv: -kv[1])
    def shown(t):  # documented rule: five rows; a tie across the cut shows every tied name if that makes at most seven rows, else one summary line
        c = t[4][1] if len(t) > 5 else 0
        if len(t) <= 5 or t[5][1] < c: return t[:5], 0, 0
        hi = [x for x in t if x[1] > c]; tie = [x for x in t if x[1] == c]
        return (hi + tie, 0, 0) if len(hi) + len(tie) <= 7 else (hi, len(tie), c)
    badw = []; cut = 0
    for y in YRS:
        st = E[str(y)]["st"]
        for sec, (t, nm, who) in zip(wl[y][1:3], [(tal([r[2] for r in st if r[1] < 4]), lambda k: D["R"][k], "rider"), (tal([D["TP"][r[3]] for r in st if r[3] >= 0]), lambda k: D["K"][k], "team project")]):
            rows, n, c = shown(t); cut += n > 0
            want = [[nm(k), v] for k, v in rows]; note = ""
            if n: note = f"{n}{' other' if rows else ''} {who}{'s' if n > 1 else ''} won {str(c) + ' stages' if c > 1 else 'one stage'}{' each' if n > 1 else ''}."
            hidden = [v for k, v in t if [nm(k), v] not in want]
            if sec["rows"] != want or sec["note"] != note or (hidden and max(hidden) > min((v for k, v in rows), default=10 ** 9)) or len(sec["rows"]) > 7: badw.append((y, who, sec["rows"][:2], want[:2], sec["note"], note))
    ok(not badw and cut >= 10, f"uniformity: 'Most stage wins' and 'Wins by team project' equal an independent recount in all 12 editions; no name is hidden while a rider with fewer wins is shown; equal totals beyond the cut are summarised, never silently dropped ({cut} summary lines) {badw[:2]}")
    ok(not junk and not tips, f"uniformity: no NaN, undefined, null, Infinity or [object] in the text, tooltips or labels of any edition {junk[:3]} {tips[:3]}")
    jb = {}
    for y in YRS:
        page.evaluate(f"document.querySelector('.tab[data-y=\"{y}\"]').click()")
        for j in range(4):
            page.evaluate(f"document.querySelector('.tg[data-j=\"{j}\"]').click()"); jb[(y, j)] = page.evaluate("[document.querySelectorAll('.st .jb').length, [...document.querySelectorAll('.st .jb')].filter(e => !e.textContent.trim()).length, document.querySelector('.rhd span').textContent]")
        page.evaluate("document.querySelector('#xs').click()")
    ok(all(v[0] == 21 and v[1] == 0 for v in jb.values()), "uniformity: the stage strip shows a holder band for every stage under each of the 4 jerseys in all 12 editions (48 combinations)")
    dm = []
    for t in range(5):
        n = page.evaluate(f"document.querySelectorAll('.st:not(.rs)').length - E[S.y].st.filter(r => r[1] === {t}).length"); page.evaluate(f"document.querySelector('.lg[data-t=\"{t}\"]').click()")
        dm.append((page.evaluate("document.querySelectorAll('.st.dim').length") == n)); page.evaluate(f"document.querySelector('.lg[data-t=\"{t}\"]').click()")
    ok(all(dm) and page.evaluate("document.querySelectorAll('.st.dim').length") == 0, "terrain focus dims exactly the stages of the other terrain classes, and toggles off")
    # ---- route map: one marker, line and list row per stage in all 12 editions; geometry, labels, scale bar, linking, pinning, terrain focus
    mp = {}
    for y in YRS:
        page.evaluate(f"document.querySelector('.tab[data-y=\"{y}\"]').click()"); mp[y] = page.evaluate(MAPCHK)
    ok(all(v["n"] == [21, 21, 21, 21] and v["order"] and v["num"] and v["terr"] and v["label"] for v in mp.values()), "route map: in all 12 editions 21 markers, 21 lines and 21 list rows in stage order 1-21, numbered, in the terrain colour of the stage strip, and an SVG text alternative naming the edition and the two end towns")
    ok(all(v["shape"][0] == v["shape"][1] and v["shape"][2] == v["shape"][3] for v in mp.values()) and sum(v["shape"][3] for v in mp.values()) == 16, "route map: one straight line per stage that changes town and a dashed ring for each of the 16 stages that start and finish in the same town")
    ok(all(v["tips"] for v in mp.values()), "route map: every marker, line and list row of all 12 editions names the stage, both towns, the length, the terrain and the winner, identically on the marker and the line")
    ok(all(v["gap"] >= v["minGap"] - .01 and v["inside"] and v["lead"][0] == v["lead"][1] and v["lead"][2] <= 100 for v in mp.values()), f"route map: no two markers touch (closest pair {min(v['gap'] for v in mp.values()):.1f} px, marker diameter {mp[2015]['minGap']:.0f} px), every marker stays inside the map, and each marker moved off a neighbour keeps a leader line to its true point (at most {max(v['lead'][2] for v in mp.values()):.0f} px away)")
    ok(all(v["box"] for v in mp.values()), "route map: in all 12 editions the whole visible area lies inside the clipped base map (no empty strip at an edge)")
    ok(all(abs(v["scale"][0] - 1) < .005 for v in mp.values()) and max(v["scale"][1] for v in mp.values()) < .06, f"route map: the scale bar equals 1 degree of latitude / 111.19 km at the centre of every map (within 0.5 %); the scale at any stage town differs from it by at most {100 * max(v['scale'][1] for v in mp.values()):.1f} %")
    ok(all(v["lab"][0] >= 6 and v["lab"][1] == 0 for v in mp.values()), f"route map: {min(v['lab'][0] for v in mp.values())}-{max(v['lab'][0] for v in mp.values())} orientation labels per edition (Grand Depart, towns, mountain ranges); none overlaps a marker or another label or leaves the map")
    ok(all(v["base"] >= 20 and v["fra"] == 1 for v in mp.values()), "route map: the base map draws at least 20 countries, France in its own lighter fill")
    page.evaluate("document.querySelector('.tab[data-y=\"2022\"]').click()")
    page.hover('#mpl .mpr[data-s="12"]'); hv = page.evaluate(HOVER)
    ok(hv["n"] == 4 and hv["where"] == "#mapv,#mapv,#mpl,#strip" and hv["ov"] >= 5 and hv["tip"] == "1" and "Stage 12" in hv["text"], f"route map: hovering a list row highlights its stage on the map (marker and line), in the stage strip and in the list, draws the route with both town names, and shows the tooltip {hv}")
    page.mouse.move(5, 5); ok(page.evaluate("[document.querySelectorAll('.hs').length, document.querySelector('#mpo').children.length]") == [0, 0], "route map: moving away clears the stage highlight and the overlay")
    page.hover('#mapv .stg.mk[data-s="9"] .dsk'); hv = page.evaluate(HOVER)
    ok(hv["n"] == 4 and hv["where"] == "#mapv,#mapv,#mpl,#strip" and "Stage 9" in hv["text"], "route map: hovering a marker highlights the same stage in the list and in the stage strip")
    page.mouse.move(5, 5); page.hover('.st[data-s="5"]'); hv = page.evaluate(HOVER)
    ok(hv["n"] == 4 and hv["where"] == "#mapv,#mapv,#mpl,#strip", "route map: hovering a stage card highlights that stage on the map")
    page.mouse.move(5, 5); page.focus('#mpl .mpr[data-s="7"]'); hv = page.evaluate(HOVER)
    ok(hv["n"] == 4 and hv["tip"] == "1" and "Stage 7" in hv["text"], "route map: keyboard focus on a list row gives the same highlight and tooltip as hovering"); page.evaluate("document.activeElement.blur()")
    ok(page.evaluate("document.querySelectorAll('#mapv [tabindex], #mapv [role=button]').length") == 0 and page.evaluate("document.querySelectorAll('#mpl [tabindex=\"0\"]').length") == 21 and page.evaluate("document.querySelector('#mpl').getAttribute('role')") == "group" and bool(page.evaluate("document.querySelector('#mpl').getAttribute('aria-label')")), "route map: markers are not extra tab stops; the 21 list rows are the keyboard and screen-reader route, in a labelled group")
    w12 = page.evaluate("E[2022].st[11][2]"); nw = page.evaluate(f"E[2022].st.filter(r => r[2] === {w12} && r[1] < 4).length")
    page.click('#mpl .mpr[data-s="12"]'); page.mouse.move(5, 5); pn_ = page.evaluate(f"""() => ({{sel: S.sel.join(), pins: document.querySelectorAll('#mapv .stg.pin').length, rows: document.querySelectorAll('#mpl .mpr.sel').length, lab: [...document.querySelectorAll('#mapv .mplb text')].filter(t => t.textContent === sur(R[{w12}]).toUpperCase()).length, sw: getComputedStyle(document.querySelector('#mapv .stg.mk.pin .dsk')).strokeWidth, st: getComputedStyle(document.querySelector('#mapv .stg.mk.pin .dsk')).stroke, chip: getComputedStyle(document.querySelector('#sbc .chip')).borderLeftColor}})""")
    ok(pn_["sel"] == str(w12) and pn_["pins"] == 2 * nw and pn_["rows"] == nw and pn_["lab"] == nw and pn_["sw"] == "3.5px" and pn_["st"] == pn_["chip"], f"route map: clicking a stage row pins its winner: his {nw} stage(s) get a ring in his colour on the map, a name label and a highlighted row, and the selection bar shows the chip {pn_}")
    page.mouse.move(5, 5); page.click('#mapv .stg.mk[data-s="12"] .dsk'); ok(page.evaluate("S.sel.length") == 0 and page.evaluate("document.querySelectorAll('#mapv .stg.pin').length") == 0, "route map: clicking the marker again unpins the winner")
    # keyboard: the pointer rests on the base map, which the redraw replaces (the browser then sends a stray mouseover); the focused row must keep its highlight and tooltip
    bx = page.evaluate("(() => { const r = document.querySelector('#mapv svg').getBoundingClientRect(); return [r.left + 12, r.top + 12] })()")
    page.mouse.move(*bx); page.focus('#mpl .mpr[data-s="6"]'); page.keyboard.press("Tab"); page.keyboard.press("Shift+Tab")
    page.keyboard.press("Enter"); page.wait_for_timeout(250); k1 = page.evaluate(HOVER); a1 = page.evaluate("[S.sel.length, document.activeElement.dataset.s, document.activeElement.classList.contains('sel')]")
    page.keyboard.press("Space"); page.wait_for_timeout(250); k2 = page.evaluate(HOVER); a2 = page.evaluate("[S.sel.length, document.activeElement.dataset.s, document.activeElement.classList.contains('sel')]")
    ok(a1 == [1, "6", True] and a2 == [0, "6", False] and k1["n"] == 4 and k2["n"] == 4 and k1["tip"] == "1" and k2["tip"] == "1" and k1["ov"] >= 5, f"route map: Enter pins and Space unpins from the keyboard with the pointer resting on the map; focus, the stage highlight and the tooltip all stay {a1} {a2} {k1} {k2}")
    page.mouse.move(5, 5); page.evaluate("document.activeElement.blur()")
    page.evaluate("document.querySelector('.tab[data-y=\"2015\"]').click()"); page.click('#mpl .mpr[data-s="9"]')
    ok(page.evaluate("S.sel.length") == 0 and page.evaluate("document.querySelector('#mpl .mpr[data-s=\"9\"]').getAttribute('role')") == "img" and page.evaluate("document.querySelector('#mpl .mpr[data-s=\"9\"]').hasAttribute('data-r')") is False, "route map: a team time trial (2015 stage 9) has no rider to pin: its row is not a button and a click does nothing")
    fo = []
    for t in range(5):
        n = page.evaluate(f"E[S.y].st.filter(r => r[1] === {t}).length"); page.click(f'#mapl .lg[data-t="{t}"]')
        fo.append(page.evaluate("[document.querySelectorAll('#mapv .stg.dim').length, document.querySelectorAll('#mpl .mpr.dim').length, !document.querySelector('#xm').hidden, S.tf]") == [2 * (21 - n), 21 - n, True, t]); page.click(f'#mapl .lg[data-t="{t}"]')
    page.click('#mapl .lg[data-t="2"]'); page.click('#xm')
    ok(all(fo) and page.evaluate("[S.tf, document.querySelector('#xm').hidden, document.querySelectorAll('#mapv .stg.dim').length]") == [-1, True, 0], "route map: the terrain buttons under the map dim the stages of the other terrains on the map and in the list, toggle off, and the panel Reset clears the focus")
    rt = page.evaluate("(() => { const t = performance.now(); for (let i = 0; i < 5; i++) route(); return (performance.now() - t) / 5 })()")
    ok(rt < 150, f"route map: drawing the map takes {rt:.0f} ms (limit 150 ms)")
    ok("Straight lines" in page.evaluate("document.querySelector('#map .sub').textContent") and "not the roads taken" in page.evaluate("document.querySelector('#map .sub').textContent") and "Natural Earth" in page.evaluate("document.querySelector('#map .mpc').textContent") and "GeoNames" in page.evaluate("document.querySelector('#map .mpc').textContent"), "route map: the panel says plainly that the lines are not the roads and credits its sources")
    rs = page.evaluate(r"""() => { const P = new DOMParser(), out = {cards: 0, rows: 0, bad: []};
      for (const m of D.M) { const c = P.parseFromString(card(m), 'text/html').body, r = P.parseFromString(row(m), 'text/html').body, id = m[0];
        const kv = [...c.querySelectorAll('.kv > div')], mn = c.querySelectorAll('.mn'), cells = [...r.querySelectorAll('.c')];
        const good = c.querySelector('h3').textContent.trim() === R[id] && kv.length === 3 && kv.every(d => d.querySelector('b').textContent.trim() && d.querySelector('span').textContent.trim()) && mn.length === 2 && mn[0].querySelectorAll('em').length === 4 && mn[1].querySelectorAll('em').length === 4
          && c.querySelector('small').textContent.trim() && cells.length === 12 && r.querySelector('.lv').textContent.trim() === m[4] + '%' && cells.every((x, k) => x.classList.contains('e') ? !GR[id][Y[k]] : x.textContent.trim() === String(GR[id][Y[k]][0])) && !/NaN|undefined|null|\[object/.test(c.textContent + r.textContent);
        out.cards++; if (good) out.rows++; else out.bad.push(R[id]) } return out }""")
    ok(rs["cards"] == len(D["M"]) == 681 and rs["rows"] == 681 and not rs["bad"], f"uniformity: every one of the {rs['cards']} riders has the same card and heatmap-row structure (name, team projects, 3 figures, 4+4 counters, 12 cells) {rs['bad'][:3]}")

    # heatmap: a continuous log-rank gradient; one fill per rank in every edition, monotone lightness, readable text, a legend that matches the cells
    hm = page.evaluate(r"""() => { const P = new DOMParser(), seen = {}; let n = 0;
      for (const m of D.M) { const r = P.parseFromString(row(m), 'text/html').body;
        for (const c of r.querySelectorAll('.c:not(.e)')) { const rk = +c.textContent; n++; (seen[rk] = seen[rk] || new Set()).add(c.style.backgroundColor + '|' + c.style.color) } }
      const gb = getComputedStyle(document.querySelector('#hml .gb')).backgroundImage, g = document.querySelector('#hml .gl');
      return {n, nmax: NMAX, seen: Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, [...v]])), grad: gb,
        ticks: [...document.querySelectorAll('#hml .gk')].map(t => [+t.textContent, parseFloat(t.style.left)]), notcl: document.querySelectorAll('#hml .hk i.e').length,
        role: g.getAttribute('role'), label: g.getAttribute('aria-label') || '', title: document.querySelector('#hml .gt').textContent} }""")
    def rgb(t): return [int(x) for x in re.findall(r"\d+", t)[:3]]
    def lin(c): return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (x / 255 for x in c)]
    def lum(c): l = lin(c); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]
    def labl(x):
        X = .4124564 * x[0] + .3575761 * x[1] + .1804375 * x[2]; Yv = .2126729 * x[0] + .7151522 * x[1] + .0721750 * x[2]; Z = .0193339 * x[0] + .1191920 * x[1] + .9503041 * x[2]
        f = lambda t: t ** (1 / 3) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29
        fx, fy, fz = f(X / .95047), f(Yv), f(Z / 1.08883); return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))
    def lab(c): return labl(lin(c))
    def de(a, b): return sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** .5
    # colour-vision deficiency: Machado, Oliveira and Fernandes (2009), severity 1.0, applied to linear RGB and clipped to the display gamut
    CVD = {"protanopia": [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]],
           "deuteranopia": [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]],
           "tritanopia": [[1.255528, -.076749, -.178779], [-.078411, .930809, .147602], [.004733, .691367, .303900]]}
    def sim(m, c): x = lin(c); return labl([min(1, max(0, sum(m[i][j] * x[j] for j in range(3)))) for i in range(3)])
    def dsim(m, a, b): return sum((p - q) ** 2 for p, q in zip(sim(m, a), sim(m, b))) ** .5
    def cr(a, b): x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)
    seen = {int(k): v for k, v in hm["seen"].items()}; NM = hm["nmax"]
    one = all(len(v) == 1 for v in seen.values()) and min(seen) == 1 and max(seen) == NM
    fill = {k: rgb(v[0].split("|")[0]) for k, v in seen.items()}; ink = {k: rgb(v[0].split("|")[1]) for k, v in seen.items()}
    ks = sorted(fill); ls = [lab(fill[k])[0] for k in ks]; mono = all(ls[i] >= ls[i + 1] - 1e-9 for i in range(len(ls) - 1))
    mincr = min(cr(fill[k], ink[k]) for k in ks)
    ok(one and hm["n"] == 1832 == page.evaluate("Object.values(GR).reduce((a, g) => a + Object.values(g).filter(Boolean).length, 0)"),
       f"heatmap: {hm['n']} classified cells; every finishing position from 1 to {NM} has exactly one fill, the same in every edition and for every rider")
    ok(mono and ls[0] - ls[-1] >= 60, f"heatmap: lightness never rises with a worse position (L* {ls[0]:.0f} for 1st down to {ls[-1]:.0f} for {NM}th), so the scale also reads in black and white")
    dd = {pr: de(fill[pr[0]], fill[pr[1]]) for pr in [(1, 2), (2, 3), (1, 3), (3, 10), (10, 20), (20, 50), (50, 100), (100, NM)]}
    ok(dd[(1, 3)] >= 40 and dd[(1, 2)] >= 20 and dd[(2, 3)] >= 15 and min(dd.values()) >= 12,
       f"heatmap: 1st, 2nd and 3rd are told apart (colour difference dE*ab {dd[(1, 2)]:.0f}, {dd[(2, 3)]:.0f}, and {dd[(1, 3)]:.0f} for 1st against 3rd); every step 3-10-20-50-100-{NM} is at least {min(dd.values()):.0f}")
    cv = {k: ([sim(m, fill[r])[0] for r in sorted(fill)], dsim(m, fill[1], fill[2]), dsim(m, fill[2], fill[3]), dsim(m, fill[1], fill[3])) for k, m in CVD.items()}
    ok(all(all(v[0][i] >= v[0][i + 1] - 1e-6 for i in range(len(v[0]) - 1)) and v[1] >= 8 and v[2] >= 15 and v[3] >= 25 for v in cv.values()),
       "heatmap: simulated colour-vision deficiency (" + "; ".join(f"{k}: dE {v[1]:.0f}, {v[2]:.0f}, {v[3]:.0f} for 1st-2nd, 2nd-3rd, 1st-3rd" for k, v in cv.items()) + ") keeps the podium apart and lightness in order")
    ok(mincr >= 4.5, f"heatmap: the printed rank has at least {mincr:.2f}:1 contrast against every fill (black or white, whichever is darker on that fill)")
    stops = [(rgb(a), float(b)) for a, b in re.findall(r"(rgb\([^)]*\)) ([\d.]+)%", hm["grad"])]
    def at(pc):
        for (c0, p0), (c1, p1) in zip(stops, stops[1:]):
            if p0 <= pc <= p1: u = 0 if p1 == p0 else (pc - p0) / (p1 - p0); return [a + (b - a) * u for a, b in zip(c0, c1)]
    tk = dict(hm["ticks"]); dk = max(de(at(tk[r]), fill[r]) for r in tk if r in fill)
    ok(len(stops) >= 20 and stops[0][1] == 0 and stops[-1][1] == 100 and de(stops[0][0], fill[1]) < 1 and de(stops[-1][0], fill[NM]) < 1 and dk <= 3,
       f"heatmap legend: a {len(stops)}-stop gradient bar whose ends are the colours of 1st and {NM}th place and whose colour under every tick is within dE {dk:.1f} of the cells")
    pos = [tk[r] for r in sorted(tk)]
    ok(sorted(tk) == [1, 2, 3, 5, 10, 20, 50, 100, NM] and pos == sorted(pos) and abs(pos[0]) < .01 and abs(pos[-1] - 100) < .01
       and all(abs(tk[r] - 100 * math.log(r) / math.log(NM)) < .01 for r in tk) and hm["notcl"] == 1 and hm["role"] == "img" and "log scale" in hm["label"] and "log scale" in hm["title"].lower(),
       "heatmap legend: ticks at 1, 2, 3, 5, 10, 20, 50, 100 and the largest field sit at 100*ln(rank)/ln(largest field) per cent, plus a 'not classified' key and a text alternative that names the log scale")


    # ---- heuristic-review fixes (docs/DESIGN.md): one quantity per bar length, one meaning per hue, one identity colour per rider, uncertainty drawn, help in reach
    yrs = [int(y) for y in D["y"]] if "y" in D else list(range(2015, 2027)); badbar = []; badband = []
    for y in yrs:
        page.evaluate(f"document.querySelector('.tab[data-y=\"{y}\"]').click()")
        r = page.evaluate(r"""() => { const g = E[S.y].gc.slice(0, 10), mx = g[9][2] || 1, w = [...document.querySelectorAll('#gcv .bar2 i')].map(i => i.style.width);
          return {w, exp: g.map(([r, t, s], i) => i ? Math.max(2, 100 * s / mx) : null), aria: [...document.querySelectorAll('#gcv .bar2')].every(b => b.getAttribute('aria-hidden') === 'true')} }""")
        good = len(r["w"]) == 10 and r["w"][0].endswith("px") and float(r["w"][0][:-2]) <= 8 and all(r["w"][i].endswith("%") and abs(float(r["w"][i][:-1]) - r["exp"][i]) < .01 for i in range(1, 10)) and r["aria"]
        good = good and all(float(r["w"][i][:-1]) <= float(r["w"][i + 1][:-1]) + 1e-9 for i in range(1, 9))
        if not good: badbar.append((y, r["w"][:3]))
        for j in range(4):
            page.evaluate(f"document.querySelector('.tg[data-j=\"{j}\"]').click()")
            c = page.evaluate(r"""(j) => { const h = JF[j], rgb = h => 'rgb(' + [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(', ') + ')';
              return {got: [...new Set([...document.querySelectorAll('.st .jb')].map(e => getComputedStyle(e).backgroundColor))], ok: [rgb(h), rgb('#434D6B'), rgb('#2A3042')]} }""", j)
            if not set(c["got"]) <= set(c["ok"]): badband.append((y, j, c["got"]))
        page.evaluate("document.querySelector('.tg[data-j=\"0\"]').click()")
    ok(not badbar, f"final classification: in all 12 editions the winner is a 7 px marker at zero and every other bar is 100*gap/(tenth rider's gap) (one quantity per length), non-decreasing, hidden from assistive technology {badbar[:2]}")
    ok(not badband, f"stage strip: in all 12 editions and under all 4 jerseys the holder band is the jersey colour (final winner), grey (other holders) or dark (none): no terrain or rider hue is reused as a second code {badband[:2]}")
    page.evaluate("document.querySelector('.tab[data-y=\"2026\"]').click()")
    idc = page.evaluate(r"""() => { const hx = c => { const m = c.match(/\d+/g).map(Number); return '#' + m.slice(0, 3).map(v => v.toString(16).padStart(2, '0')).join('') }, ids = CH.slice(),
        lines = [...document.querySelectorAll('#lines svg path[stroke-width="3"]')].map(p => p.getAttribute('stroke').toLowerCase()),
        cards = [...document.querySelectorAll('#cards .rc')].map(c => c.style.getPropertyValue('--pc').trim().toLowerCase()),
        avs = [...document.querySelectorAll('.av.on')].map(a => hx(a.style.backgroundColor)), podOn = document.querySelectorAll('#podb .av.on').length;
      return {ids, lines, cards, avs, podOn, rows: ids.map(id => hx(document.querySelector(`#hm .hr[data-r="${id}"] .av`).style.backgroundColor || 'rgb(0,0,0)'))} }""")
    ok(len(idc["ids"]) == 3 and idc["lines"] == idc["cards"] and len(set(idc["lines"])) == 3 and len(idc["avs"]) == 6 and sorted(idc["avs"]) == sorted(idc["lines"] * 2) and idc["podOn"] == 0,
       f"colour identity (nothing pinned): the three featured riders have the same colour in the line chart, the card and the heatmap avatar; no other avatar carries a hue {idc['lines']}")
    ids = page.evaluate("vis().slice(0, 6).map(m => m[0])"); pick = [ids[2], ids[0], ids[4]]
    for i in pick: page.evaluate(f"document.querySelector('#hm .hr[data-r=\"{i}\"]').click()")
    pin = page.evaluate(r"""(pick) => { const hx = c => { const m = c.match(/\d+/g).map(Number); return '#' + m.slice(0, 3).map(v => v.toString(16).padStart(2, '0')).join('') };
      return pick.map((id, k) => ({chip: document.querySelectorAll('#sbc .chip')[k].style.getPropertyValue('--c').trim().toLowerCase(), line: [...document.querySelectorAll('#lines svg path[stroke-width="3"]')][k].getAttribute('stroke').toLowerCase(),
        card: document.querySelectorAll('#cards .rc')[k].style.getPropertyValue('--pc').trim().toLowerCase(), av: hx(document.querySelector(`#hm .hr[data-r="${id}"] .av`).style.backgroundColor),
        sel: [...document.querySelectorAll(`.sel[data-r="${id}"]`)].map(e => e.style.getPropertyValue('--pc').trim().toLowerCase())})) }""", pick)
    ok(all(len({q["chip"], q["line"], q["card"], q["av"], *q["sel"]}) == 1 and len(q["sel"]) >= 2 for q in pin) and len({q["chip"] for q in pin}) == 3,
       "colour identity (three riders pinned in an arbitrary order): chip, line, card, heatmap avatar and every highlighted element of the same rider share one colour, and the three riders differ")
    c2 = page.evaluate(r"""() => { const rgb = h => 'rgb(' + [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(', ') + ')', ok = new Set([rgb(JF[0]), rgb('#434D6B'), rgb('#2A3042')]);
      return [...new Set([...document.querySelectorAll('.st .jb')].map(e => getComputedStyle(e).backgroundColor))].filter(c => !ok.has(c)) }""")
    ok(not c2, f"stage strip: pinning riders does not recolour the holder bands (pinned holders are outlined, not filled) {c2}")
    page.evaluate("document.querySelector('#xr').click()")
    lv = page.evaluate(r"""() => { const P = new DOMParser(), bad = [];
      for (const m of D.M) { const c = P.parseFromString(card(m), 'text/html').body, ci = c.querySelector('.ci'); const [, , , , lv, lo, hi] = m;
        const good = ci && ci.getAttribute('role') === 'img' && ci.getAttribute('aria-label').includes(`Level ${lv} %`) && ci.getAttribute('aria-label').includes(`${lo} to ${hi} %`) && parseFloat(ci.querySelector('i').style.left) === lo
          && Math.abs(parseFloat(ci.querySelector('i').style.width) - Math.max(1, hi - lo)) < 1e-9 && parseFloat(ci.querySelector('b').style.left) === lv && lo <= lv && lv <= hi && c.querySelector('.lvd').getAttribute('data-tip').includes('shrunk');
        if (!good) bad.push(R[m[0]]) } return bad }""")
    ok(not lv, f"uncertainty: all 681 cards draw the 95 % interval as a bar on a 0-100 % track, with the level marked inside it, a text alternative and a definition on hover or focus {lv[:3]}")
    sp = page.evaluate(r"""() => { const K = ['mg', 'sp', 'km', 'fr', 'lc', 'dw'];
      return [...document.querySelectorAll('#cmpg .mini')].map((m, i) => { const svg = m.querySelector('svg'), W = +svg.getAttribute('width'), H = +svg.getAttribute('height'), v = Y.map(y => X[y][K[i]]), cs = [...svg.querySelectorAll('circle')],
          tip = k => cs[k].dataset.tip.split('<br>')[1], xs = [...svg.querySelectorAll('text.xl')], yl = [...svg.querySelectorAll('text:not(.xl)')].filter(t => /^20\d\d$/.test(t.textContent)),
          inside = xs.every(t => { const b = t.getBBox(); return b.x >= 0 && b.y >= 0 && b.x + b.width <= W && b.y + b.height <= H }),
          clear = xs.every(t => yl.every(u => { const a = t.getBBox(), b = u.getBBox(); return a.x + a.width < b.x || b.x + b.width < a.x || a.y + a.height < b.y || b.y + b.height < a.y }));
        return {n: xs.length, texts: xs.map(t => t.textContent), want: [tip(v.indexOf(Math.max(...v))), tip(v.indexOf(Math.min(...v)))], inside, clear} }) }""")
    ok(len(sp) == 6 and all(q["n"] == 2 and sorted(q["texts"]) == sorted(q["want"]) and q["inside"] and q["clear"] for q in sp),
       "sparklines: each of the six small multiples labels its largest and smallest value directly; the labels stay inside the drawing and clear of the year labels")
    ok(page.evaluate("[...document.querySelectorAll('#lines svg text.axl')].map(t => t.textContent).join()") == "Finishers beaten" and page.evaluate("document.querySelector('#hm .lvh').getAttribute('tabindex') === '0' && document.querySelector('#hm .lvh').dataset.tip.includes('shrunk towards the field mean')")
       and page.evaluate("(() => { const t = document.querySelector('#i-riders').textContent; return t.includes('Level is the share of finishers a rider beat') && t.includes('log scale') && t.includes('not classified') })()") and page.evaluate("!!document.querySelector('#hml .gb')"),
       "orientation: the line chart's axis names what it plots, the colour key sits above the heatmap, the Level column is defined on hover or focus, and the panel's note defines colour, blank cells and Level on demand")
    tb = []
    for sel in ["#cmpg circle", "#gap rect[data-tip]", "#mixc rect[data-tip]", "#lines circle", ".st:not(.rs)", ".st .jb", "#hm .c:not(.e)", ".lvd"]:
        el = page.locator(sel).nth(3 if sel != ".lvd" else 0); el.scroll_into_view_if_needed(); el.hover(force=True); page.wait_for_timeout(80)
        t = page.evaluate("(() => { const e = document.querySelector('#tip'); return [e.textContent, e.querySelectorAll('b').length, getComputedStyle(e).opacity] })()")
        if re.search(r"[<>]|&lt;|&gt;|&amp;", t[0]) or t[1] < 1 or float(t[2]) < 1 or len(t[0]) < 6: tb.append((sel, t[0][:60]))
    ok(not tb, f"tooltips: every kind of hover target (small multiples, field spread, course bars, level lines, stage cards, holder bands, heatmap cells, level definition) shows formatted text with a bold title and no literal tags {tb[:2]}")
    page.evaluate("window.scrollTo(0, 0)"); page.click("#help")
    last = None  # smooth scrolling: poll until the position stops changing (wait_for_function would need eval, which the page's CSP forbids)
    for _ in range(40):
        page.wait_for_timeout(150); cur = page.evaluate("Math.round(scrollY)")
        if cur == last: break
        last = cur
    hp = page.evaluate("[document.querySelector('#how').open, document.activeElement.tagName, document.activeElement.parentElement.id, Math.round(document.querySelector('#how').getBoundingClientRect().top), innerHeight, document.querySelector('#help').getAttribute('aria-controls'), document.querySelector('#help').getAttribute('aria-label')]")
    ok(hp[0] is True and hp[1] == "SUMMARY" and hp[2] == "how" and 0 <= hp[3] < hp[4] - 60 and hp[5] == "how" and hp[6] == "How to read this",
       f"help: the always-visible 'How to read this' button in the selection bar opens the explanation, scrolls to it and moves keyboard focus there {hp}")

    mm = D["M"]; anyx = {m[0] for m in mm if sum(m[7:11]) or sum(m[11:15]) or m[2] <= 10}; notes = page.evaluate("document.querySelector('#how').textContent")
    ok(f"only {len(anyx)} of the {len(mm)} riders have a stage win" in notes and "Pogacar, not Pogačar" in notes and "limited to 0–100 %" in notes, "notes: the rider-type statement quotes figures computed from the data; the names and 0-100 % limit notes are present")

    # ---- 3. interaction (fresh page: empty Undo history)
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    S0 = page.evaluate("JSON.stringify(S)"); win = D["A"]["2026"][0]; ev = page.evaluate
    # the most-combative swatch is a red race number (a bib with four pins and a number), not a page icon (D-72)
    bb = ev("(()=>{const s=document.querySelector('.jc .sw.bb'),k=s.querySelector('svg').getBoundingClientRect(),r=s.getBoundingClientRect(),y=document.querySelector('symbol#bib');return [Math.round(r.width),Math.round(r.height),Math.round(k.width),getComputedStyle(s).backgroundColor,y.querySelectorAll('rect').length,y.querySelector('path').getAttribute('d').split('M').length-1,(y.querySelector('text')||{}).textContent||'',document.querySelectorAll('.jc .sw').length]})()")
    ok(bb[:5] == [38, 38, 27, "rgb(228, 0, 43)", 1] and bb[5] == 4 and bb[6].isdigit() and bb[7] == 5, f"icons: the most-combative swatch is a red race number (outline, four pins, a number) at 27 px in a 38 px square, among 5 award swatches ({bb})")
    ev("document.querySelector('.pb.p0').click()")
    ok(ev("S.sel") == [win] and ev("document.querySelectorAll('.chip').length") == 1 and ev("document.querySelector('#sbn').textContent") == "1 rider · 2026" and ev("!document.querySelector('#ubtn').disabled"), "interaction: clicking the podium winner pins him (chip, count, Undo enabled)")
    ok(ev(f"document.querySelectorAll('[data-r=\"{win}\"].sel').length") >= 3, "interaction: a pinned rider is highlighted in every panel (podium, jersey cards, classification, heatmap, stage strip)")
    ev("document.querySelector('#ubtn').click()")
    ok(ev("S.sel") == [] and ev("document.querySelectorAll('.chip').length") == 0 and ev("document.querySelector('#ubtn').disabled"), "interaction: Undo removes the pin and disables itself when the history is empty")
    ev("document.querySelector('.gcr').click()"); ev("document.querySelector('.gcr').click()")
    ok(ev("S.sel") == [], "interaction: clicking a pinned rider again unpins him")
    for _ in range(8): ev("document.querySelector('#hm .hr[aria-pressed=\"false\"]').click()")
    ok(ev("S.sel.length") == 6 and ev("document.querySelectorAll('.chip').length") == 6, "interaction: at most six riders can be pinned (the oldest pin drops out)")
    ev("document.querySelector('#xr').click()")
    ok(ev("S.sel.length") == 0 and ev("document.querySelector('#xr').hidden"), "interaction: the Riders panel Reset clears pins and hides itself")
    ok(ev("S.mn") == 1 and ev("vis().length") == 681, "defaults: the Riders list starts with all 681 riders (minimum Tours = 1), so every rider can be found")
    page.fill("#find", "pogacar"); page.keyboard.press("Enter"); pg = ev("S.sel.length == 1 ? R[S.sel[0]] : ''")
    ok("Poga" in pg and ev("document.querySelectorAll('#sbc .chip').length") == 1 and ev("document.querySelector('#find').value") == "", "interaction: the finder ignores accents and case ('pogacar' adds the rider as a chip and empties the box)")
    page.fill("#find", "ÉGAN BER"); page.keyboard.press("Enter"); ok(ev("S.sel.map(i => R[i]).some(n => /Egan Bernal/i.test(n))"), "interaction: the finder folds accents and case typed by the user ('ÉGAN BER' adds Egan Bernal)")
    page.fill("#find", "visma"); page.keyboard.press("Enter"); tk = ev("S.tm"); n1 = ev("vis().length")
    ok(len(tk) == 1 and ev("D.K[S.tm[0]]").startswith("Visma") and 0 < n1 < 681 and ev("vis().every(m => RP[m[0]].has(S.tm[0]))") and ev("document.querySelectorAll('#sbc .chip.tmc').length") == 1 and ev("document.querySelector('#xr').hidden") is False, f"interaction: choosing a team in the finder adds a team chip and keeps only riders who rode for that project in the Riders list, with the panel Reset {tk} {n1}")
    page.fill("#find", ev("D.K.find(k => k.startsWith('Alpecin')) + ' (team)'")); page.keyboard.press("Enter"); n1b = ev("vis().length")
    ok(ev("S.tm.length") == 2 and n1b > n1 and ev("vis().every(m => S.tm.some(p => RP[m[0]].has(p)))") and ev("document.querySelectorAll('#sbc .chip.tmc').length") == 2, f"interaction: several teams can be selected at once; the list shows the riders of any of them ({n1} -> {n1b})")
    ev("document.querySelector('#sbc .chip.tmc button').click()"); ok(ev("S.tm.length") == 1 and ev("document.querySelectorAll('#sbc .chip.tmc').length") == 1, "interaction: the × on a team chip removes only that team")
    ev("document.querySelector('#xr').click()")
    ok(ev("S.sel.length") == 0 and ev("S.tm.length") == 0 and ev("document.querySelector('#xr').hidden"), "interaction: the Riders panel Reset clears pins and teams and hides itself")
    page.select_option("#mn", "6"); n2 = ev("vis().length")
    ok(0 < n2 < 681 and ev("vis().every(m => m[1] >= 6)"), "interaction: the minimum-Tours filter narrows the list")
    ev("document.querySelector('#xr').click()"); ev("document.querySelector('#act').click()")
    ok(0 < ev("vis().length") < 681 and ev("vis().every(m => GR[m[0]][L])") and ev("document.querySelector('#act').getAttribute('aria-pressed')") == "true", "interaction: 'Finished the 2026 Tour' keeps only riders classified in 2026")
    ev("document.querySelector('#xr').click()"); ev("document.querySelector('.pb.p0').click()"); page.fill("#find", "visma"); page.keyboard.press("Enter"); ev("document.querySelector('.lg.t2').click()")
    ok(ev("S.sel.length") == 1 and ev("S.tm.length") == 1 and ev("S.tf") == 2 and ev("document.querySelectorAll('#sbc .chip').length") == 3, "interaction: a rider, a team and a terrain focus appear as three chips, each with its own ×")
    ev("document.querySelector('#sbc .chip.tfc button').click()"); ok(ev("S.tf") == -1 and ev("document.querySelectorAll('#sbc .chip.tfc').length") == 0 and ev("S.sel.length") == 1, "interaction: the × on the terrain chip removes only the terrain focus")
    ev("document.querySelector('.lg.t2').click()"); ev("document.querySelector('#clrall').click()")
    ok(ev("JSON.stringify(S)") == S0 and ev("document.querySelector('#clrall').disabled"), "interaction: Clear all removes every chip (riders, teams, terrain focus) and returns to the initial state")
    ev("document.querySelectorAll('.tr')[0].click()"); ev("document.querySelectorAll('.tr')[1].click()")
    ok(ev("S.tm.length") == 2 and ev("document.querySelector('#xt').hidden") is False and ev("document.querySelectorAll('.tr.tmf').length") == 2 and ev("document.querySelectorAll('#sbc .chip.tmc').length") == 2, "interaction: clicking team rows selects several team projects, highlighted in the panel and shown as chips; the panel Reset appears")
    ev("document.querySelector('#xt').click()"); ok(ev("S.tm.length") == 0 and ev("document.querySelectorAll('#sbc .chip.tmc').length") == 0, "interaction: the Teams panel Reset removes the team selection")
    ev("document.querySelector('.tg[data-j=\"1\"]').click()")
    ok(ev("S.jr") == 1 and "Green jersey" in ev("document.querySelector('.rhd span').textContent") and ev("document.querySelector('#xs').hidden") is False, "interaction: the jersey toggle switches the stage bands to the green jersey and shows the panel Reset")
    ev("document.querySelector('#xs').click()"); ok(ev("S.jr") == 0 and ev("document.querySelector('#xs').hidden"), "interaction: the Stage panel Reset returns to yellow")
    ev("document.querySelector('#mixc g[data-y=\"2019\"]').dispatchEvent(new MouseEvent('click', {bubbles: true}))"); ok(ev("S.y") == 2019, "interaction: clicking a Course design bar switches edition")
    ev("document.querySelector('#cs0 circle[data-y=\"2016\"]').dispatchEvent(new MouseEvent('click', {bubbles: true}))"); ok(ev("S.y") == 2016, "interaction: clicking a comparison dot switches edition")
    page.focus("#hm .hr[aria-pressed=\"false\"]"); page.keyboard.press("Enter"); a = ev("S.sel.length"); fa = ev("[document.activeElement.className.includes('hr'), document.activeElement.getAttribute('aria-pressed')]")
    page.keyboard.press("Space"); b = ev("S.sel.length"); fb = ev("document.activeElement.className.includes('hr')")
    ok(a == 1 and b == 0 and fa == [True, "true"] and fb, "interaction: Enter pins and Space unpins the focused heatmap row, and keyboard focus stays on that row after the view redraws")
    ev("document.querySelector('.pb.p1').click()"); page.focus("#sbc button"); page.keyboard.press("Enter")
    ok(ev("S.sel.length") == 0 and ev("document.activeElement.id") == "sbc", "interaction: removing the last chip with the keyboard moves focus to the selection bar, not to the top of the page")
    page.focus(".tab[data-y=\"2021\"]"); page.keyboard.press("Enter"); ok(ev("S.y") == 2021 and ev("document.activeElement.dataset.y") == "2021", "interaction: Enter on an edition tab switches edition and keeps focus on that tab")
    page.wait_for_timeout(120); page.locator(".gcr").first.hover(force=True); ok(ev("document.querySelectorAll('.hl').length") >= 2, "interaction: hovering a rider highlights him in every panel")
    page.mouse.move(5, 5); page.hover(".st:not(.rs)"); ok(ev("getComputedStyle(document.querySelector('#tip')).opacity") == "1" and "Stage" in ev("document.querySelector('#tip').textContent"), "interaction: hovering a stage shows its tooltip")
    snap = ev("JSON.stringify(S)"); ev("document.querySelector('.pb.p1').click()"); ev("document.querySelector('.tg[data-j=\"2\"]').click()"); ev("document.querySelector('.tg[data-j=\"3\"]').click()")
    changed = ev("JSON.stringify(S)") != snap
    for _ in range(3): ev("document.querySelector('#ubtn').click()")
    ok(changed and ev("JSON.stringify(S)") == snap, "interaction: three actions (a pin and two jersey toggles) are undone by three clicks on Undo")
    ev("document.querySelector('#clrall').click()")

    # ---- 3a. two groups of panels, display names, defaults and what Clear all resets (D-70)
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    gp = ev("""(() => { const q = s => document.querySelector(s), ids = e => [...e.querySelectorAll('section')].map(x => x.id);
      return {top: [...q('main').children].map(c => c.id), ed: ids(q('#g-ed')), all: ids(q('#g-all')), edTag: [...q('#g-ed').querySelectorAll('.card')].every(c => c.querySelector('.ph .tag.ed')), allTag: [...q('#g-all').querySelectorAll('.card')].every(c => c.querySelector('.ph .tag.all')),
        roles: [q('#g-ed').getAttribute('role'), q('#g-all').getAttribute('role')], names: [q('#' + q('#g-ed').getAttribute('aria-labelledby')).textContent.trim(), q('#' + q('#g-all').getAttribute('aria-labelledby')).textContent.trim()],
        filtersInRiders: !!q('#riders #mn') && !!q('#riders #act'), oldRow: !!q('.flt'), tabsInGroup: !!q('#g-ed #tabs') || !!q('#g-all #tabs')} })()""")
    ok(gp["top"] == ["g-ed", "g-all"] and gp["ed"] == ["hero", "pod", "gcv", "spread", "strip", "map", "wins", "teams"] and gp["all"] == ["mix", "cp", "cmp", "spx", "ww", "riders"], f"groups: the page has two blocks, in order: one edition (hero, podium, classification, spread, stages, map, winners, teams) and across the 12 editions (course design, course profile, comparison, field spread, who wins where, riders) {gp['top']} {gp['ed']} {gp['all']}")
    ok(gp["edTag"] and gp["allTag"] and gp["roles"] == ["group", "group"] and gp["names"] == ["One edition 2026", "Across the 12 editions"], f"groups: every panel carries the tag of its block (yellow edition tag, blue 12-edition tag); each block is a labelled group {gp['roles']} {gp['names']}")
    ok(gp["filtersInRiders"] and not gp["oldRow"] and not gp["tabsInGroup"], "groups: the minimum-Tours and finished-2026 filters sit inside the Riders panel they act on; the old filter row is gone; the edition tabs stay in the sticky header")
    page.click('a.jump[href="#g-all"]'); page.wait_for_timeout(150)
    jr = ev("(() => { const r = document.querySelector('#g-all').getBoundingClientRect(), t = document.querySelector('#top').getBoundingClientRect().bottom, b = document.querySelector('.selbar').getBoundingClientRect().bottom; return [Math.round(r.top - b), location.hash] })()")
    ok(0 <= jr[0] <= 40 and jr[1] == "#g-all", f"groups: the jump link brings the 12-edition block just under the sticky bars {jr}")
    page.click('a.jump[href="#"]'); page.wait_for_timeout(150); ok(ev("scrollY") < 5, "groups: the back link returns to the edition tabs")
    nm = ev("(() => { const id = R.indexOf('Pello Bilbao'); return [id >= 0, D.AL[id], sur(R[id]), sur('Luis Leon Sanchez'), sur('Jacques Janse Van Rensburg'), sur('Daniel Felipe Martinez'), sur('Wout Van Aert'), sur('Tadej Pogacar')] })()")
    ok(nm == [True, "Pello Bilbao Lopez De Armentia", "Bilbao", "Sanchez", "Janse Van Rensburg", "Martinez", "Van Aert", "Pogacar"], f"names: riders are shown by the name they are known by (Pello Bilbao), the registered name is kept as an alias, and the surname label is right where the generic rule fails {nm}")
    page.fill("#find", "lopez de armentia"); page.keyboard.press("Enter"); pb = ev("S.sel.map(i => R[i])"); ev("document.querySelector('#clrall').click()")
    page.fill("#find", "pello bilbao"); page.keyboard.press("Enter"); pb2 = ev("S.sel.map(i => R[i])"); ev("document.querySelector('#clrall').click()")
    ok(pb == ["Pello Bilbao"] and pb2 == ["Pello Bilbao"], f"names: the finder accepts both the name he is known by and the registered name {pb} {pb2}")
    lab = ev("[...document.querySelectorAll('#fl option')].filter(o => /Bilbao|Almeida/.test(o.value)).map(o => o.value + ' | ' + o.label)")
    ok(any(v.startswith("Pello Bilbao (rider)") and "registered as Pello Bilbao Lopez De Armentia" in v for v in lab) and any(v.startswith("João Almeida (rider)") and "Joao Almeida" in v for v in lab), f"names: the list shows the registered name next to the known-as name, and an unaccented spelling next to accented names {lab[:3]}")
    page.fill("#find", "joao almeida"); page.keyboard.press("Enter"); ja = ev("S.sel.map(i => R[i])"); jin = ev("document.querySelectorAll('#hm .hr:not(.hh)[data-r]').length > 0 && [...document.querySelectorAll('#hm .hr:not(.hh) b')].some(b => /Almeida/.test(b.textContent))"); ev("document.querySelector('#clrall').click()")
    top30 = []
    for _ in range(3): top30 += ev("[...document.querySelectorAll('#hm .hr:not(.hh):not([aria-hidden]) b')].map(b => b.textContent)"); ev("document.querySelector('[data-pg=\"r:next\"]').click()")
    ev("document.querySelector('[data-pg=\"r:first\"]').click()")
    ok(ja == ["João Almeida"] and jin and any("Evenepoel" in n for n in top30), f"defaults: João Almeida (1 Tour finished) can be found and pinned straight away, and riders with fewer than 3 Tours such as Evenepoel are within the first three pages (30 riders) {ja} {jin}")
    # Clear all returns everything to the defaults except the edition (D-70): selection, jersey, filters, sort, finder text
    ev("document.querySelector('.tab[data-y=\"2019\"]').click()"); page.select_option("#mn", "6"); ev("document.querySelector('.tg[data-j=\"1\"]').click()"); ev("document.querySelector('#act').click()"); page.select_option("#srt", "best")
    ev("document.querySelector('.pb.p0').click()"); page.fill("#find", "visma"); page.keyboard.press("Enter"); ev("document.querySelector('.lg.t2').click()"); page.fill("#find", "zz")
    pre = ev("[S.sel.length, S.tm.length, S.tf, S.mn, S.jr, S.act, S.st, document.querySelector('#clrall').disabled, document.querySelector('#sbn').textContent]")
    ev("document.querySelector('#clrall').click()")
    post = ev("[JSON.stringify(S) === JSON.stringify(Object.assign(JSON.parse(%s), {y: 2019})), document.querySelector('#find').value, document.querySelector('#clrall').disabled, document.querySelector('#mn').value, document.querySelector('#srt').value, document.querySelector('#act').getAttribute('aria-pressed'), document.querySelector('.tg[data-j=\"0\"]').getAttribute('aria-pressed'), document.querySelector('#sbn').textContent]" % json.dumps(S0))
    ev("document.querySelector('#ubtn').click()"); back = ev("[S.sel.length, S.tm.length, S.tf, S.mn, S.jr, S.act, S.st, S.y]")
    ok(pre[:8] == [1, 1, 2, 6, 1, True, "best", False] and "4 settings" in pre[8] and post == [True, "", True, "1", "lv", "false", "true", "Nothing selected · 2019"] and back == [1, 1, 2, 6, 1, True, "best", 2019],
       f"interaction: Clear all returns everything to the defaults but the edition (riders, teams, terrain, jersey, minimum Tours, finished-latest-Tour, sort, finder text), and Undo brings it all back {pre} {post} {back}")
    ev("document.querySelector('#clrall').click()"); page.select_option("#srt", "best"); ev("document.querySelector('[data-pg=\"r:next\"]').click()"); pg1 = ev("[PG.r, document.querySelector('#clrall').disabled, document.querySelector('#sbn').textContent]")
    ev("document.querySelector('#clrall').click()"); pg2 = ev("[PG.r, S.st, document.querySelector('#clrall').disabled]")
    ok(pg1 == [1, False, "1 setting · 2019"] and pg2 == [0, "lv", True], f"interaction: a changed sort alone enables Clear all and the status line counts it as a setting; Clear all also returns the Riders list to its first page {pg1} {pg2}")
    ev("document.querySelector('.tab[data-y=\"2026\"]').click()")

    # ---- 3b. keyboard and feedback
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.mouse.move(2, 2); win = D["A"]["2026"][0]; wname = ev(f"R[{win}]")
    ev("document.querySelector('.pb.p0').click()"); page.hover(".st:not(.rs)"); t_on = ev("document.querySelector('#tip').style.opacity") == "1"
    page.keyboard.press("Escape"); t_off = ev("document.querySelector('#tip').style.opacity") == "0" and ev("S.sel.length") == 1
    page.mouse.move(2, 2); page.keyboard.press("Escape"); cl = ev("[S.sel.length, document.querySelector('#ubtn').classList.contains('nudge'), document.querySelector('#clrall').disabled]")
    page.keyboard.press("Control+z"); rs = ev("S.sel")
    ok(t_on and t_off and cl == [0, True, True] and rs == [win], f"keyboard: Esc first closes a tooltip, then clears the selection and flags Undo; Ctrl+Z brings the selection back {t_on} {t_off} {cl} {rs}")
    page.select_option("#srt", "best"); page.select_option("#mn", "3"); ev("document.activeElement.blur()"); page.mouse.move(2, 2); page.keyboard.press("Escape"); es = ev("[S.st, S.mn, document.querySelector('#clrall').disabled]")
    ok(es == ["lv", 1, True], f"keyboard: Esc does what Clear all does, so it also returns a changed sort and filter to their defaults {es}")
    ev("document.querySelector('.pb.p0').click()")  # the next check starts with the winner pinned
    page.focus("#find"); page.keyboard.type("zz"); page.keyboard.press("Escape"); k1 = ev("S.sel.length"); page.keyboard.type("zz"); page.keyboard.press("Control+z"); k2 = ev("S.sel.length")
    page.fill("#find", ""); page.keyboard.press("Control+z"); k3 = ev("S.sel.length"); page.keyboard.press("Control+Shift+z"); k4 = ev("S.sel.length")
    ok(k1 == 1 and k2 == 1 and k3 == 0 and k4 == 1, f"keyboard: with text in the finder Esc and Ctrl+Z keep their native meaning and leave the selection alone; in an empty finder Ctrl+Z and Ctrl+Shift+Z reach Undo and Redo {k1} {k2} {k3} {k4}")
    page.focus('.tab[data-y="2020"]'); seq = []
    for key in ("ArrowRight", "ArrowLeft", "ArrowLeft", "Home", "End", "ArrowRight"): page.keyboard.press(key); seq.append(ev("[S.y, +document.activeElement.dataset.y]"))
    ok(seq == [[2021, 2021], [2020, 2020], [2019, 2019], [2015, 2015], [2026, 2026], [2026, 2026]], f"keyboard: arrow keys, Home and End on the edition tabs switch edition and move focus with it, and stop at both ends {seq}")
    ev("document.querySelector('#clrall').click()"); page.fill("#find", wname); page.focus("#find"); page.keyboard.press("Enter")
    f1 = ev("[S.sel.length, document.querySelector('#find').value, document.querySelector('#fm').textContent, document.activeElement.id, document.querySelector('#sbn').textContent]")
    ok(ev("S.sel") == [win] and f1[1] == "" and f1[2] == "Added " + wname + "." and f1[3] == "find" and f1[4] == "Added " + wname, f"find: Enter in the finder adds the one matching rider, empties the box, keeps focus there and says so (status line and screen-reader region) {f1}")
    page.fill("#find", wname); page.keyboard.press("Enter"); f1b = ev("[S.sel.length, document.querySelector('#sbn').textContent]")
    page.fill("#find", "van"); page.keyboard.press("Enter"); f2 = ev("[S.sel.length, S.tm.length, document.querySelector('#fm').textContent, document.querySelector('#sbn').textContent]")
    page.fill("#find", "zzzzzz"); page.keyboard.press("Enter"); f3 = ev("[S.sel.length, S.tm.length, document.querySelector('#fm').textContent, document.querySelector('#sbn').textContent]"); page.fill("#find", "")
    ok(f1b[0] == 1 and "already selected" in f1b[1] and f2[0] == 1 and f2[1] == 0 and "names match" in f2[2] and f2[3].endswith("names match “van”") and f3[0] == 1 and f3[2].startswith("Nothing matches") and f3[3] == "No match for “zzzzzz”", f"find: a name already selected, several matches or no match add nothing, and the status line says which {f1b} {f2} {f3}")
    ev("document.querySelector('#clrall').click()"); ev(f"(() => {{ const q = document.querySelector('#find'); q.value = R[{win}] + ' (rider)'; q.dispatchEvent(new InputEvent('input', {{inputType: 'insertReplacementText', bubbles: true}})) }})()")
    no = ev("[...document.querySelectorAll('#fl option')]"); nr = ev("[...document.querySelectorAll('#fl option')].filter(o => o.value.endsWith(' (rider)')).length"); nt = ev("[...document.querySelectorAll('#fl option')].filter(o => o.value.endsWith(' (team)')).length"); nk = ev("[...D.K.keys()].filter(i => used.has(i)).length")
    ok(ev("S.sel") == [win] and nr == 680 and nt == nk and nk >= 25, f"find: choosing a name from the list adds it; the list offers every rider (680 left after one is chosen) and every team project ({nt}) and no longer offers what is already chosen")
    ev("document.querySelector('#clrall').click()"); ev("document.querySelector('.pb.p0').click()"); nw = sum(1 for r in E["2026"]["st"] if r[2] == win)
    sbl = ev("document.querySelector('#sbl').textContent"); sbn = ev("document.querySelector('#sbn').textContent")
    ok(sbl == f"Selected: 1 rider. In 2026: 1 of 1 classified, best 1st; {nw} stage win{'' if nw == 1 else 's'}." and sbn == "1 rider · 2026", f"selection bar: a short visible status and a fuller sentence for screen readers (what the selection means in this edition) {sbl} | {sbn}")
    k0 = ev("D.K.findIndex((k, i) => used.has(i) && !D.M.some(m => m[1] >= 8 && RP[m[0]].has(i)))"); page.fill("#find", ev(f"D.K[{k0}] + ' (team)'")); page.keyboard.press("Enter"); page.select_option("#mn", "8"); rc1 = ev("document.querySelector('#rcount').textContent")
    sbl2 = ev("document.querySelector('#sbl').textContent"); ev("document.querySelector('#sbc .chip.tmc button').click()"); page.select_option("#mn", "1")
    other = ev(f"D.K.findIndex((k, i) => used.has(i) && !RP[{win}].has(i))"); page.fill("#find", ev(f"D.K[{other}] + ' (team)'")); page.keyboard.press("Enter"); rc2 = ev("document.querySelector('#rcount').textContent")
    ok("No rider matches all of these filters at once" in rc1 and "8+ Tours finished" in rc1 and "the pinned rider stays listed" in rc1 and "riders match" in rc2 and "1 pinned rider outside the filters stays listed" in rc2 and sbl2.startswith("Selected: 1 team, 1 rider.") and "of 1 selected team started the 2026 Tour" in sbl2, f"riders panel and selection summary: the count names the filters, says when none match all of them at once, and says that pinned riders stay listed; the sentence for screen readers counts teams and riders {rc1} | {rc2} | {sbl2}")
    ev("document.querySelector('#clrall').click()")
    # tooltips stay inside the window at the right and bottom edges, away from the pointer
    page.set_viewport_size({"width": 700, "height": 520}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    tgt = page.locator('#cs0 circle[data-y="2026"]'); tgt.scroll_into_view_if_needed(); bb = tgt.bounding_box(); page.evaluate(f"window.scrollBy(0, {bb['y'] - 500})"); bb = tgt.bounding_box(); px, py = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    page.mouse.move(px - 20, py - 20); page.mouse.move(px, py); page.wait_for_timeout(120)
    tr = page.evaluate("(() => { const r = document.querySelector('#tip').getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: innerWidth, h: innerHeight, op: document.querySelector('#tip').style.opacity} })()")
    ok(tr["op"] == "1" and tr["l"] >= 0 and tr["t"] >= 0 and tr["r"] <= tr["w"] and tr["b"] <= tr["h"] and not (tr["l"] <= px <= tr["r"] and tr["t"] <= py <= tr["b"]), f"tooltip: near the right and bottom edges it flips to the other side of the pointer and stays inside the window {tr} pointer ({px:.0f}, {py:.0f})")
    TIPF = "(() => { const r = document.querySelector('#tip').getBoundingClientRect(), a = document.activeElement.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), et: Math.round(a.top), eb: Math.round(a.bottom), h: innerHeight, op: document.querySelector('#tip').style.opacity} })()"
    page.mouse.move(2, 2); page.evaluate("document.querySelector('.lvh').scrollIntoView({block: 'end'})"); page.wait_for_timeout(150); page.focus(".lvh"); page.wait_for_timeout(100); tf = page.evaluate(TIPF)
    ok(tf["op"] == "1" and tf["t"] >= 0 and tf["b"] <= tf["h"] and (tf["b"] <= tf["et"] + 1 or tf["t"] >= tf["eb"] - 1), f"tooltip: a keyboard-focused element at the bottom edge shows its tooltip above it, inside the window {tf}")
    page.evaluate("window.scrollBy(0, 120)"); page.wait_for_timeout(150); tg = page.evaluate(TIPF)
    ok(tg["op"] == "1" and tg["t"] >= 0 and tg["b"] <= tg["h"] and (tg["b"] <= tg["et"] + 1 or tg["t"] >= tg["eb"] - 1) and tg["et"] != tf["et"], f"tooltip: when the page scrolls, the tooltip of the focused element follows it (WCAG 1.4.13: it stays until dismissed) {tg}")
    page.evaluate("window.scrollBy(0, 900)"); page.wait_for_timeout(150); th = page.evaluate("document.querySelector('#tip').style.opacity")
    ok(th == "0", f"tooltip: once the focused element has scrolled out of the window its tooltip closes {th}")
    page.evaluate("document.querySelector('.lvh').scrollIntoView({block: 'center'})"); page.wait_for_timeout(150); page.focus(".lvh"); page.keyboard.press("Escape"); page.evaluate("window.scrollBy(0, 40)"); page.wait_for_timeout(150); te = page.evaluate("document.querySelector('#tip').style.opacity")
    ok(te == "0", f"tooltip: after Esc a scroll does not bring the tooltip back {te}")
    page.set_viewport_size({"width": 1440, "height": 900}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    # dates do not move with the reader's time zone
    texts = {}
    for tz in ("UTC", "Pacific/Pago_Pago", "Pacific/Kiritimati"):
        c2 = br.new_context(viewport={"width": 1440, "height": 900}, timezone_id=tz); p2 = c2.new_page(); p2.goto(PAGE.as_uri()); p2.wait_for_selector(".kpi")
        texts[tz] = p2.evaluate("document.body.innerText + '|' + [...document.querySelectorAll('[data-tip]')].map(e => e.dataset.tip).join('|')"); c2.close()
    ok(len(set(texts.values())) == 1 and re.search(r"\b(Sat|Sun|Mon|Tue|Wed|Thu|Fri)\b", texts["UTC"]) is not None, f"time zones: every date on the page (stage cards, map list, tooltips) is the same in UTC-11, UTC and UTC+14 ({len(texts['UTC'])} characters compared)")

    # ---- 3c. expected interactions (docs/INTERACTIONS.md): the view in the address, Copy link, sort, Redo, full classification, touch inspection
    page.set_viewport_size({"width": 1440, "height": 900}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); ev = page.evaluate
    Rn = ev("R"); gid = lambda n: Rn.index(n); gc23 = D["E"]["2023"]["gc"]; h0 = ev("history.length"); q0 = ev("location.search")
    for q in ("vingegaard", "pogacar", "visma"): page.fill("#find", q); page.keyboard.press("Enter")
    ev("document.querySelector('.tab[data-y=\"2023\"]').click()"); page.select_option("#srt", "y2023"); page.select_option("#mn", "2"); ev("document.querySelector('#act').click()")
    q1 = ev("location.search"); pq = dict(x.split("=", 1) for x in q1[1:].split("&")); st1 = ev("JSON.stringify(S)")
    ok(q0 == "" and pq == {"y": "2023", "t": "visma-lease-a-bike", "r": "jonas-vingegaard,tadej-pogacar", "mn": "2", "act": "1", "s": "y2023"} and ev("history.length") == h0, f"address: the default view has a clean address; edition, team, riders (by name), filters and sort are written into it without adding history entries {q0!r} {pq}")
    p2 = ctx.new_page(); e2 = []; p2.on("pageerror", lambda e: e2.append(str(e))); p2.goto(PAGE.as_uri() + q1); p2.wait_for_selector(".kpi")
    ok(p2.evaluate("JSON.stringify(S)") == st1, "address: opening that address in a new tab restores exactly the same state (edition, team, riders, minimum Tours, latest-Tour filter, sort)")
    nscripts = ev("document.scripts.length")
    p2.goto(PAGE.as_uri() + "?y=1999&r=not-a-rider,%3Cscript%3Ealert(1)%3C%2Fscript%3E,jonas-vingegaard&t=zzz&f=zzz&mn=99&s=__proto__&j=9&act=yes&x=1"); p2.wait_for_selector(".kpi")
    hs = p2.evaluate("JSON.stringify(S)"); S0x = json.loads(hs); wv = Rn.index("Jonas Vingegaard")
    ok(S0x["sel"] == [wv] and all(S0x[k] == v for k, v in json.loads(S0)  .items() if k != "sel") and p2.evaluate("document.scripts.length") == nscripts and not e2 and "<script>alert" not in p2.evaluate("document.body.innerHTML"), f"address: unknown names, out-of-range numbers, a script tag and '__proto__' in the address are ignored; the one valid rider survives and nothing is injected {S0x['sel']} {e2}")
    p2.goto(PAGE.as_uri() + "?r=" + ",".join(__import__('re').sub(r"[^a-z0-9]+", "-", __import__('unicodedata').normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()).strip("-") for n in [Rn[m[0]] for m in D["M"][:8]])); p2.wait_for_selector(".kpi")
    ok(p2.evaluate("S.sel.length") == 6 and p2.evaluate("S.sel") == [m[0] for m in D["M"][2:8]], "address: more than six riders in a link keep the last six, as the finder does")
    ok(ev("[RS.size, TS.size, used.size, D.M.length]") == [681, ev("used.size"), ev("used.size"), 681], "address: every rider (681) and every team project has its own slug, so no name in a link can mean two entries")
    p2.close()
    page.click("#lnk"); page.wait_for_timeout(200)
    ok(ev("navigator.clipboard.readText()") == ev("location.href.split('#')[0]") and ev("document.querySelector('#sbn').textContent") == "Link copied" and "r=jonas-vingegaard" in ev("navigator.clipboard.readText()"), "copy link: the chain button puts the address of this exact view on the clipboard and says so")
    ev("document.querySelector('a.jump[href=\"#g-all\"]').click()"); page.wait_for_timeout(200); ev("document.querySelector('#clrall').click()")
    ok(ev("location.hash") == "#g-all" and "r=" not in ev("location.search"), "address: the page anchors (jump links) and the view state live side by side: clearing the selection updates the query and keeps the anchor")
    ev("document.querySelector('#help').click()"); page.wait_for_timeout(150); start = ev("JSON.stringify(S)"); exs = ev("[...document.querySelectorAll('#how a.ex')].map(a => a.textContent)")
    chk = {"2023": "S.y == 2023 && S.sel.length == 2 && R[S.sel[0]] == 'Jonas Vingegaard' && R[S.sel[1]] == 'Tadej Pogacar'", "Visma": "S.y == 2025 && S.tm.length == 1 && D.K[S.tm[0]].startsWith('Visma')", "mountain": "S.y == 2024 && TN[S.tf] == 'Mountain' && S.sel.length == 1",
           "Portuguese": "S.sel.map(i => R[i]).join() == 'João Almeida,Rúben Guerreiro,Nélson Oliveira,Rui Costa' && S.st == 'best'"}; rs3 = {}
    for a in exs:
        key = next(k for k in chk if k in a); page.click(f'#how a.ex:has-text("{a}")')
        for _ in range(50):
            if ev("scrollY") < 5: break
            page.wait_for_timeout(100)
        page.wait_for_timeout(300)
        rs3[key] = (ev(chk[key]), ev("scrollY") < 5, ev("document.querySelector('#sbn').textContent").startswith("Showing: "))
    ok(len(exs) == 4 and all(all(v) for v in rs3.values()), f"examples: the four 'Try these views' links apply their view without reloading, scroll to the top and say what is shown {rs3}")
    page.keyboard.press("Control+z"); ok(ev("JSON.stringify(S)") != start and ev("H.length") >= 3, "examples: an example is one undoable step")
    # --- sort
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); names = "[...document.querySelectorAll('#hm .hr:not(.hh):not([aria-hidden]) b')].map(e => e.textContent)"
    ok(ev("[...document.querySelectorAll('#srt option')].map(o => o.value)") == ["lv", "best", "tours", "name"] + ["y" + str(y) for y in range(2015, 2027)] and ev("document.querySelector('#srt').value") == "lv", "sort: the Riders list offers Level (default), Best rank, Tours finished, Name and the rank in each of the 12 editions")
    page.select_option("#srt", "y2023"); got = ev(names)[:5]
    ok(got == [Rn[g[0]] for g in gc23[:5]] and ev("document.querySelector('#srt').value") == "y2023" and not ev("document.querySelector('#xr').hidden") and "s=y2023" in ev("location.search"), f"sort: 'Rank in 2023' lists the riders in the order of the 2023 classification {got}")
    page.select_option("#srt", "name"); nm3 = []
    for _ in range(3): nm3 += ev(names); ev("document.querySelector('[data-pg=\"r:next\"]').click()")
    ok(len(nm3) == 30 and ev("n => n.every((x, i) => !i || n[i - 1].localeCompare(x) <= 0)", nm3), "sort: 'Name' lists riders alphabetically, page after page")
    page.select_option("#srt", "best"); b = ev("RX.slice(0, 30).map(m => m[2])"); ok(b[0] == 1 and b == sorted(b), f"sort: 'Best rank' lists the best finishers first {b[:6]}")
    page.select_option("#srt", "tours"); t = ev("RX.slice(0, 30).map(m => m[1])"); ok(t == sorted(t, reverse=True), "sort: 'Tours finished' lists the most experienced riders first")
    ev("document.querySelector('#clrall').click()"); rc = gid("Rui Costa"); page.fill("#find", "rui costa"); page.keyboard.press("Enter"); page.select_option("#srt", "y2023")
    ok(ev(names)[0] == "Rui Costa" and ev("document.querySelector('#hm .hh .srt') && document.querySelector('#hm .hh .srt').getAttribute('aria-label')").endswith("sorted by this column"), "sort: pinned riders stay at the top of a sorted list, and the heading of the sorted column is marked")
    ev("document.querySelector('#xr').click()"); ok(ev("S.st") == "lv" and ev("document.querySelector('#srt').value") == "lv" and ev("S.sel.length") == 0, "sort: the Riders Reset restores the default order along with the other panel settings")
    page.keyboard.press("Control+z"); ok(ev("S.st") == "y2023" and ev("S.sel.length") == 1, "sort: Undo brings the sort and the selection back")
    # --- redo
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    for q in ("vingegaard", "pogacar"): page.fill("#find", q); page.keyboard.press("Enter")
    d0 = ev("document.querySelector('#rbtn').disabled"); page.focus("body"); page.keyboard.press("Control+z"); s1 = ev("S.sel.length"); d1 = ev("document.querySelector('#rbtn').disabled"); page.click("#rbtn"); s2 = ev("S.sel.length")
    page.keyboard.press("Control+z"); page.keyboard.press("Control+z"); s3 = ev("S.sel.length"); page.keyboard.press("Control+Shift+z"); s4 = ev("S.sel.length"); page.keyboard.press("Control+y"); s5 = ev("S.sel.length")
    page.keyboard.press("Control+z"); page.fill("#find", "kuss"); n_before = ev("S.sel.length"); page.keyboard.press("Control+z"); keep = ev("S.sel.length") == n_before; page.fill("#find", "kuss"); page.keyboard.press("Enter"); d2 = ev("document.querySelector('#rbtn').disabled")
    ok(d0 and (s1, d1, s2, s3, s4, s5) == (1, False, 2, 0, 1, 2) and d2 and keep, f"redo: the button, Ctrl+Shift+Z and Ctrl+Y redo what Undo took back (also from an empty finder box), a new action empties the redo list, and Ctrl+Z leaves the selection alone while text is typed in the finder {(s1, d1, s2, s3, s4, s5, d2, keep)}")
    # --- selected riders who finished lower; every finisher as a table
    page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    rank = lambda n: ev(f"GR[{gid(n)}] && GR[{gid(n)}][2023] ? GR[{gid(n)}][2023][0] : 0")
    ok(rank("Rui Costa") > 10, f"selected rider: Rui Costa finished {rank('Rui Costa')}th in 2023, below the top ten")
    base = ev("document.querySelectorAll('#gcv .list .gcr').length"); page.fill("#find", "rui costa"); page.keyboard.press("Enter")
    sep1 = ev("[document.querySelector('#gcv .gcs') && document.querySelector('#gcv .gcs').textContent, document.querySelectorAll('#gcv .gx .gcr').length, document.querySelector('#gcv .gx .gcr .rk').textContent, document.querySelectorAll('#gcv .list .gcr').length]")
    ok(base == 10 and sep1 == ["Selected rider", 1, str(rank("Rui Costa")), 10], f"selected rider: a selected rider who finished below the page on screen is listed under the pager with his own rank, and the page itself stays at ten rows {sep1}")
    page.fill("#find", "joao almeida"); page.keyboard.press("Enter"); r2 = ev("[document.querySelector('#gcv .gcs').textContent, document.querySelectorAll('#gcv .gx .gcr').length]")
    ok(r2 == ["Selected rider", 1], f"selected rider: a selected rider who did not finish that Tour adds no row {r2}")
    page.fill("#find", "pello bilbao"); page.keyboard.press("Enter"); r3 = ev("[document.querySelector('#gcv .gcs').textContent, [...document.querySelectorAll('#gcv .gx .gcr')].map(r => +r.querySelector('.rk').textContent)]")
    ok(r3 == ["Selected riders", sorted([rank("Pello Bilbao"), rank("Rui Costa")])], f"selected rider: several selected riders are listed in finishing order {r3}")
    ev("document.querySelector('#clrall').click()")
    d = ev("[document.querySelector('#alld').open, document.querySelector('#allds').textContent, document.querySelectorAll('#allt tbody tr').length, document.querySelector('#allt caption').textContent, [...document.querySelectorAll('#allt th')].every(t => t.scope === 'col')]")
    ok(d == [False, "Show every finisher of 2023 as a table (150)", 0, "Final classification: every finisher", True], f"table: every finisher of the edition is one click away, closed by default and labelled {d}")
    page.click("#allds"); page.wait_for_timeout(150)
    d = ev("[document.querySelectorAll('#allt tbody tr').length, document.querySelector('#allt tbody tr td:last-child').textContent, document.querySelector('#allds').textContent, document.querySelectorAll('#allt tbody button.lk').length]")
    ok(d[0] == len(gc23) and d[1] == ev("f(E[2023].wt)") and d[2].startswith("Hide") and d[3] == len(gc23), f"table: opened, it has one row per finisher (150 in 2023), the winner's time first and a pin button on every rider {d}")
    page.click("#allt tbody tr:nth-child(40) button.lk"); w40 = Rn[gc23[39][0]]
    ok(ev("S.sel.map(i => R[i])") == [w40] and ev("document.querySelectorAll('#allt tr.sel').length") == 1 and ev("[...document.querySelectorAll('#gcv .gcr')].pop().previousElementSibling.textContent").startswith("Selected rider"), f"table: a rider's name pins him ({w40}), and the classification list picks him up")
    ev("document.querySelector('.tab[data-y=\"2024\"]').click()"); ok(ev("document.querySelectorAll('#allt tbody tr').length") == len(D["E"]["2024"]["gc"]) and ev("document.querySelector('#allds').textContent").startswith("Hide every finisher of 2024"), "table: it follows the edition tabs while open")
    # --- read-only (D-68): no downloads
    ev("document.querySelector('.tab[data-y=\"2023\"]').click()")
    ev("document.querySelector('#clrall').click()"); page.fill("#find", "visma"); page.keyboard.press("Enter"); page.select_option("#srt", "best"); ev("document.querySelector('[data-pg=\"r:next\"]').click()")
    words = ev("(() => { const b = document.body.cloneNode(true); b.querySelectorAll('script, style').forEach(e => e.remove()); return b.textContent + ' ' + [...b.querySelectorAll('[aria-label], [title]')].map(e => (e.getAttribute('aria-label') || '') + ' ' + (e.getAttribute('title') || '')).join(' ') })()")
    ok(ev("document.querySelectorAll('[data-csv], a[download], [id^=csv]').length") == 0 and ev("typeof csv + typeof csvx + typeof dl") == "undefinedundefinedundefined" and not re.search(r"\bcsv\b|download", words, re.I) and not downloads,
       f"read-only (D-68): no control offers a CSV or any download, the page holds no code that builds a file, and nothing in this run triggered a download {downloads[:2]}")
    # --- labels never collide; riders who share a surname get an initial
    page.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar,adam-yates,simon-yates"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    bb = ev("[...document.querySelectorAll('#gap text[data-lb]')].map(t => { const b = t.getBBox(); return [t.textContent, b.x, b.y, b.width, b.height] })")
    ov2 = [(a[0], b[0]) for i, a in enumerate(bb) for b in bb[i + 1:] if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]]
    ok(len(bb) == 4 and not ov2 and {"A. YATES", "S. YATES"} <= {a[0] for a in bb}, f"labels: four neighbouring finishers keep four readable labels, and the Yates brothers read A. YATES and S. YATES {[a[0] for a in bb]} {ov2}")
    # --- touch: dragging a finger along the field-spread chart reads the finisher at each position; a mouse is left alone
    ev("document.querySelector('#gap').scrollIntoView({block: 'center'})"); page.wait_for_timeout(200); geo = ev("(() => { const g = document.querySelector('#gap')._g, r = document.querySelector('#gap svg').getBoundingClientRect(); return [r.left + g.x(40) * r.width / g.w, r.top + 60, r.left + g.x(100) * r.width / g.w, r.left + g.x(5) * r.width / g.w, getComputedStyle(document.querySelector('#gap svg')).touchAction, g.n] })()")
    page.evaluate("(a) => document.querySelector('#gap svg').dispatchEvent(new PointerEvent('pointerdown', {pointerType: 'touch', clientX: a[0], clientY: a[1], bubbles: true}))", [geo[0], geo[1]]); t1 = ev("[document.querySelector('#tip').style.opacity, document.querySelector('#tip').textContent, document.querySelectorAll('#gap line.scrub').length]")
    page.evaluate("(a) => document.querySelector('#gap svg').dispatchEvent(new PointerEvent('pointermove', {pointerType: 'touch', clientX: a[0], clientY: a[1], bubbles: true}))", [geo[2], geo[1]]); t2 = ev("document.querySelector('#tip').textContent")
    page.evaluate("(a) => document.querySelector('#gap svg').dispatchEvent(new PointerEvent('pointermove', {pointerType: 'mouse', clientX: a[0], clientY: a[1], bubbles: true}))", [geo[3], geo[1]]); t3 = ev("document.querySelector('#tip').textContent")
    ok(t1[0] == "1" and "Rank 40 of" in t1[1] and t1[2] == 1 and "Rank 100 of" in t2 and t3 == t2 and geo[4] == "pan-y", f"touch: pointer events of a finger read the finisher at the touched position (rank 40, then 100) and draw a guide line; the page still scrolls vertically (touch-action {geo[4]}); mouse events are left to the existing hover {t1[1][:30]!r} {t2[:30]!r}")
    pt = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2); tp3 = pt.new_page(); tp3.goto(PAGE.as_uri() + "?y=2023"); tp3.wait_for_selector(".kpi"); tp3.evaluate("document.fonts.ready"); tp3.evaluate("document.querySelector('#gap').scrollIntoView({block: 'center'})"); tp3.wait_for_timeout(300)
    g3 = tp3.evaluate("(() => { const g = document.querySelector('#gap')._g, r = document.querySelector('#gap svg').getBoundingClientRect(); return [r.left + g.x(75) * r.width / g.w, r.top + 80] })()"); tp3.touchscreen.tap(g3[0], g3[1]); tp3.wait_for_timeout(200)
    tt = tp3.evaluate("[document.querySelector('#tip').style.opacity, document.querySelector('#tip').textContent, document.querySelector('#tip').getBoundingClientRect().bottom <= " + str(g3[1]) + " + 4]")
    ok(tt[0] == "1" and re.search(r"Rank (7[4-6]) of", tt[1]) and tt[2], f"touch: a real tap on the chart on a phone-sized touch screen shows the finisher at that position above the finger {tt[1][:34]!r}")
    ok(tp3.evaluate("S.sel.length") == 0 and tp3.evaluate("document.querySelectorAll('#gap line.scrub').length") == 1, "touch: a tap only inspects: the rider is not pinned by the click a browser adds after a tap, and the guide line stays while the tooltip is open")
    tp3.evaluate("scrollBy(0, 160)"); tp3.wait_for_timeout(250)
    ok(tp3.evaluate("[document.querySelector('#tip').style.opacity, document.querySelectorAll('#gap line.scrub').length]") == ["0", 0], "touch: scrolling the page closes the tooltip and removes the guide line")
    pt.close()
    # --- pages: ten rows at a time and a panel that keeps its size (D-58); short notes on demand (D-59)
    page.set_viewport_size({"width": 1440, "height": 900}); page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    CP = r"""(() => ({ label: document.querySelector('#pg-c .pgl').textContent, dis: [...document.querySelectorAll('#pg-c button')].map(b => b.getAttribute('aria-disabled')),
        ranks: [...document.querySelectorAll('#gcv .list .gcr:not([aria-hidden])')].map(r => +r.querySelector('.rk').textContent), gw: document.querySelectorAll('#gcv .list .gw').length,
        ph: document.querySelectorAll('#gcv .list .gcr[aria-hidden]').length, selrows: document.querySelectorAll('#gcv .list .gcr.sel').length,
        last: (() => { const w = [...document.querySelectorAll('#gcv .list .gcr:not([aria-hidden]) .bar2 i')].map(i => i.style.width); return w[w.length - 1] })(),
        first: document.querySelector('#gcv .list .gcr .bar2 i').style.width,
        h: Math.round(document.querySelector('#gcv').getBoundingClientRect().height * 10) / 10, y: Math.round(document.querySelector('#pg-c').getBoundingClientRect().top + scrollY), doc: document.documentElement.scrollHeight }))()"""
    nxt = lambda k: ev(f"document.querySelector('[data-pg=\"{k}\"]').click()")
    c1 = ev(CP)
    ok(c1["label"] == "Positions 1–10 of 150" and c1["dis"] == ["true", "true", "false", "false"] and c1["ranks"] == list(range(1, 11)) and c1["gw"] == 1 and ev("!document.querySelector('#more') && !document.querySelector('.more') && !('lim' in S)"),
       f"pages: the final classification opens on positions 1-10 with the first-page buttons disabled; the old 'Show more' button and row limit are gone {c1['label']} {c1['dis']}")
    nxt("c:next"); c2 = ev(CP)
    ok(c2["label"] == "Positions 11–20 of 150" and c2["ranks"] == list(range(11, 21)) and c2["gw"] == 0 and c2["dis"] == ["false"] * 4 and c2["last"] == "100%" and c2["first"] not in ("100%", "7px"),
       f"pages: next shows positions 11-20; only the winner is styled as the winner; the bars use the page's own scale, so the last row is full width {c2['label']} {c2['first']} {c2['last']}")
    nxt("c:last"); c3 = ev(CP)
    ok(c3["label"] == "Positions 141–150 of 150" and c3["ranks"] == list(range(141, 151)) and c3["dis"] == ["false", "false", "true", "true"], f"pages: the last-page button reaches positions 141-150, where the next and last buttons are disabled {c3['label']} {c3['dis']}")
    nxt("c:first"); seen = []
    for _ in range(15): seen.append(ev(CP)); nxt("c:next")
    ok([s["ranks"][0] for s in seen] == list(range(1, 150, 10)) and len({s["h"] for s in seen}) == 1 and len({s["y"] for s in seen}) == 1 and len({s["doc"] for s in seen}) == 1,
       f"pages: through all 15 pages of 2023 the panel, the pager and the whole document keep exactly the same size, so nothing below moves {sorted({s['h'] for s in seen})} {sorted({s['doc'] for s in seen})}")
    page.focus('[data-pg="c:next"]'); page.keyboard.press("Enter"); k1 = ev("[document.querySelector('#pg-c .pgl').textContent, document.activeElement.dataset.pg]")
    nxt("c:first"); page.focus('[data-pg="c:next"]'); page.keyboard.press("Enter"); page.keyboard.press("Space"); k2 = ev("[document.querySelector('#pg-c .pgl').textContent, document.activeElement.dataset.pg, document.querySelector('#pg-c .pgl').getAttribute('aria-live')]")
    pb = ev("[...document.querySelectorAll('.pgr button, .ib')].map(b => { const r = b.getBoundingClientRect(); return Math.min(r.width, r.height) })")
    ok(k1 == ["Positions 141–150 of 150", "c:next"] and k2 == ["Positions 21–30 of 150", "c:next", "polite"] and min(pb) >= 24,
       f"pages: the buttons work with Enter and Space and keep the focus; a disabled end button stays focusable and does nothing; the range is announced politely; every pager and note button is at least 24 px {k1} {k2} {min(pb)}")
    band = ev(r"""(() => { const g = document.querySelector('#gap')._g, b = document.querySelector('#gap rect.band'), t = document.querySelector('#gap text.bnd'), x = +b.getAttribute('x'); return [x, x + +b.getAttribute('width'), g.x(20.5), g.x(30.5), t.textContent] })()""")
    nxt("c:first"); b1 = ev("document.querySelector('#gap text.bnd').textContent")
    ok(abs(band[0] - band[2]) < 1 and abs(band[1] - band[3]) < 1 and band[4] == "21–30" and b1 == "top 10", f"pages: the shaded band of the Field spread chart follows the page on screen (positions 21-30, then 'top 10') {band}")
    ys = [y for y in range(2015, 2027) if len(D["E"][str(y)]["gc"]) % 10]; y1 = ys[0]; n1 = len(D["E"][str(y1)]["gc"])
    ev(f"document.querySelector('.tab[data-y=\"{y1}\"]').click()"); q0 = ev(CP); nxt("c:last"); q1 = ev(CP)
    ev("document.querySelector('.tab[data-y=\"2023\"]').click()"); q2 = ev(CP)
    ok(len(q1["ranks"]) == n1 % 10 and q1["ph"] == 10 - n1 % 10 and q1["h"] == q0["h"] and q1["y"] == q0["y"] and q2["label"] == "Positions 1–10 of 150",
       f"pages: a last page with fewer than ten rows ({y1}: {n1 % 10}) is padded with invisible rows so the panel keeps its size, and changing edition returns to page 1 {len(q1['ranks'])} {q1['ph']} {q2['label']}")
    two = [gc23[39][0], gc23[2][0]]; ev(f"set(() => {{ S.sel = [{two[0]}, {two[1]}] }})"); nxt("c:first"); sseen = []
    gx = lambda: ev("[document.querySelector('#gcv .gcs').textContent, [...document.querySelectorAll('#gcv .gx .gcr')].map(r => +r.querySelector('.rk').textContent)]")
    for _ in range(15): c = ev(CP); sseen.append([gx(), c["h"], c["y"], c["selrows"]]); nxt("c:next")
    ok(all(s[0] == ["Selected riders", [3, 40]] for s in sseen) and len({s[1] for s in sseen}) == 1 and len({s[2] for s in sseen}) == 1 and [s[3] for s in sseen][:5] == [1, 0, 0, 1, 0] and sseen[0][3] == 1,
       f"pages: selected riders are listed under the pager with their position whichever page is shown (ranks 3 and 40 here), highlighted in place on their own page, and the panel size does not change from page to page {sseen[0]} {[s[3] for s in sseen][:5]}")
    ev("document.querySelector('#clrall').click()")

    # --- the Riders list in pages of ten, with pinned riders always on top
    page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    RPG = r"""(() => ({ label: document.querySelector('#pg-r .pgl').textContent, dis: [...document.querySelectorAll('#pg-r button')].map(b => b.getAttribute('aria-disabled')),
        ids: [...document.querySelectorAll('#hm .hr:not(.hh):not([aria-hidden])')].map(r => +r.dataset.r), ph: document.querySelectorAll('#hm .hr[aria-hidden]').length,
        h: Math.round(document.querySelector('#hm').getBoundingClientRect().height * 10) / 10, y: Math.round(document.querySelector('#pg-r').getBoundingClientRect().top + scrollY),
        doc: document.documentElement.scrollHeight, count: document.querySelector('#rcount').textContent }))()"""
    order = ev("vis().map(m => m[0])"); r1 = ev(RPG)
    ok(r1["label"] == "Riders 1–10 of 681" and r1["ids"] == order[:10] and r1["dis"] == ["true", "true", "false", "false"] and r1["count"] == "681 of 681 riders match" and ev("!document.querySelector('#lnote') && !document.querySelector('#riders .note')"),
       f"pages: the Riders list opens on riders 1-10 of 681 in Level order, and the count line says only how many riders match {r1['label']} | {r1['count']}")
    nxt("r:next"); r2 = ev(RPG); nxt("r:last"); r3 = ev(RPG)
    ok(r2["label"] == "Riders 11–20 of 681" and r2["ids"] == order[10:20] and r3["label"] == "Riders 681 of 681" and r3["ids"] == order[680:] and r3["ph"] == 9 and r3["h"] == r1["h"] and r3["y"] == r1["y"],
       f"pages: next shows the next ten in the same order; the last page holds the last rider and is padded to the same height {r2['label']} {r3['label']} {r3['ph']}")
    nxt("r:first"); hs, yy, npg = set(), set(), 0
    while True:
        r = ev(RPG); hs.add((r["h"], r["doc"])); yy.add(r["y"]); npg += 1
        if r["dis"][2] == "true": break
        nxt("r:next")
    ok(npg == 69 and len(hs) == 1 and len(yy) == 1, f"pages: all {npg} pages of the rider list keep the list, the pager and the document at the same size {sorted(hs)}")
    nxt("r:first"); nxt("r:next"); pid = ev("vis()[12][0]"); ev(f"document.querySelector('#hm .hr[data-r=\"{pid}\"]').click()"); r4 = ev(RPG); nxt("r:next"); r5 = ev(RPG)
    rest = [i for i in order if i != pid]
    ok(r4["label"] == "Other riders 11–20 of 680" and r4["ids"] == [pid] + rest[10:20] and r5["label"] == "Other riders 21–30 of 680" and r5["ids"] == [pid] + rest[20:30] and r5["h"] == r4["h"] and r5["y"] == r4["y"],
       f"pages: a pinned rider moves to the top and stays there on every page, the page does not jump, and the count excludes him {r4['label']} {r5['label']}")
    hs, yy = set(), set(); nxt("r:first")
    while True:
        r = ev(RPG); hs.add(r["h"]); yy.add(r["y"])
        if r["dis"][2] == "true": break
        nxt("r:next")
    ok(len(hs) == 1 and len(yy) == 1, f"pages: with a pinned rider on top, every page of the list is still the same size {sorted(hs)}")
    nxt("r:first"); nxt("r:next"); page.select_option("#mn", "3"); r6 = ev(RPG); tot = ev("vis().filter(m => !S.sel.includes(m[0])).length")
    nxt("r:next"); page.select_option("#srt", "name"); r7 = ev(RPG)
    ok(r6["label"] == f"Other riders 1–10 of {tot}" and r7["label"].startswith("Other riders 1–10 of"), f"pages: changing a filter or the sort order returns to the first page {r6['label']} | {r7['label']}")
    nxt("r:next"); page.click("#xr"); r8 = ev(RPG)
    ok(r8["label"] == "Riders 1–10 of 681" and ev("[S.sel.length, S.mn, S.st]") == [0, 1, "lv"], f"pages: the panel Reset clears pins and filters and returns to the first page {r8['label']}")
    ev("set(() => { S.tm = [D.TP[E[2023].tb[0][0]]] })"); r9 = ev(RPG); nvis = ev("vis().length"); ev("document.querySelector('#clrall').click()")
    ok(r9["count"].startswith(f"{nvis} of 681 riders match · team ") and 0 < nvis < 681, f"pages: choosing a team in the selection bar narrows the list and the count names the team {r9['count'][:90]}")

    # --- keyboard: the Field spread chart can be read and used without a pointer (INTERACTIONS F1)
    page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    KS = lambda: ev("(() => { const t = document.querySelector('#tip'); return [document.activeElement.id, t.style.opacity, t.innerText.replace(/\\n/g, ' | '), document.querySelectorAll('#gap line.scrub').length, S.sel.length, document.querySelector('#fm').textContent] })()")
    ev("document.querySelector('button[aria-label=\"About the field spread chart\"]').focus()"); page.keyboard.press("Tab"); page.wait_for_timeout(120); kk = [KS()]
    for key in ("ArrowRight", "Shift+ArrowRight", "End", "Home", "PageDown"): page.keyboard.press(key); page.wait_for_timeout(50); kk.append(KS())
    rk = [re.search(r"Rank (\d+) of 150", k[2]).group(1) if re.search(r"Rank (\d+) of 150", k[2]) else "" for k in kk]
    ok(kk[0][0] == "gap" and rk == ["1", "2", "12", "150", "1", "11"] and all(k[1] == "1" and k[3] == 1 for k in kk) and "Rank 11 of 150" in kk[-1][5],
       f"keyboard: Tab reaches the Field spread chart; the arrows move one position, Shift+arrow ten, End and Home the ends, Page Down ten; a guide line follows and the rider is announced {rk}")
    page.keyboard.press("Enter"); kp = KS(); page.keyboard.press("ArrowRight"); ka = KS(); page.keyboard.press("Escape"); ke = KS()
    ok(kp[4] == 1 and kp[0] == "gap" and "Rank 12 of 150" in ka[2] and ke[1] == "0" and ke[3] == 0 and ke[4] == 1 and ev("getComputedStyle(document.querySelector('#gap')).outlineStyle") == "solid",
       f"keyboard: Enter pins the rider at the position and the focus stays on the chart; the arrows go on from there; Esc closes the tooltip and the guide line and keeps the pin {kp[4]} {ka[2][:20]!r} {ke[1:5]}")
    ev("document.querySelector('#clrall').click()")

    # --- short notes on demand ("i" buttons, popovers) and the text left on the page
    ibs = ev("[...document.querySelectorAll('.ib')].map(b => [b.getAttribute('aria-label'), b.getAttribute('popovertarget'), b.getAttribute('aria-expanded'), !!document.getElementById(b.getAttribute('popovertarget'))])")
    ok(len(ibs) == 5 and len({b[0] for b in ibs}) == 5 and all(b[0].startswith("About ") and b[2] == "false" and b[3] for b in ibs), f"notes: five 'i' buttons, each with its own name and a note to open {ibs}")
    ev("document.querySelector('#find').value = ''"); page.fill("#find", "jonas vingegaard"); page.keyboard.press("Enter"); page.click('#gcv .ib'); page.wait_for_timeout(120); n1_ = ev("[document.querySelector('#i-gcv').matches(':popover-open'), document.querySelector('#gcv .ib').getAttribute('aria-expanded'), document.querySelector('#i-gcv').getBoundingClientRect().width, document.querySelector('#i-gcv').textContent.includes('scale is set by the last rider')]")
    page.keyboard.press("Escape"); page.wait_for_timeout(120); n2_ = ev("[document.querySelector('#i-gcv').matches(':popover-open'), document.querySelector('#gcv .ib').getAttribute('aria-expanded'), S.sel.length, document.activeElement === document.querySelector('#gcv .ib')]")
    ok(n1_[0] and n1_[1] == "true" and n1_[2] > 250 and n1_[3] and n2_ == [False, "false", 1, True], f"notes: the button opens a note that says how the bars are scaled; Esc closes only the note (the selection stays) and returns the focus to the button {n1_} {n2_}")
    page.click('#gcv .ib'); page.click('#i-gcv .btn'); n3_ = ev("[document.querySelector('#i-gcv').matches(':popover-open'), document.activeElement === document.querySelector('#gcv .ib')]")
    page.click('#gcv .ib'); page.mouse.click(1250, 420); page.wait_for_timeout(120); n4_ = ev("[document.querySelector('#i-gcv').matches(':popover-open'), S.sel.length]")
    ok(n3_ == [False, True] and n4_ == [False, 1], f"notes: the Close button and a click elsewhere close the note, and that click does not pin or unpin anything underneath {n3_} {n4_}")
    page.click('#spread .ib'); n5_ = ev("document.querySelector('#i-spread').textContent"); page.keyboard.press("Escape"); page.click('#riders .ib'); n6_ = ev("document.querySelector('#i-riders').textContent"); page.keyboard.press("Escape")
    ok("Page Up and Page Down" in n5_ and "Enter pins the rider" in n5_ and "log scale" in n6_ and "not classified" in n6_ and "Level is the share of finishers a rider beat" in n6_, "notes: the Field spread note gives the keyboard route and the Riders note defines colour, blank cells and Level")
    tw = ev(r"""(() => { const v = e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed', t = [...document.querySelectorAll('.sub:not([hidden]), .gh p, .key')].filter(v), w = e => e.textContent.trim().split(/\s+/).filter(Boolean).length;
        return { each: t.map(e => [e.id || e.className, w(e)]), total: t.reduce((a, e) => a + w(e), 0), max: Math.max(...t.map(w)) } })()""")
    ok(tw["max"] <= 18 and tw["total"] <= 90, f"text: every line of explanation that stays on the page is at most 18 words and all of them together at most 90 (now {tw['total']}; longest {tw['max']}); definitions live in the notes and in 'How to read this' {tw['each']}")
    dup = ev("(() => { const t = [...document.querySelectorAll('.sub:not([hidden]), .gh p, .key')].map(e => e.textContent.trim()); return t.length - new Set(t).size })()")
    ok(dup == 0, "text: no sentence is repeated between panels")
    # --- coverage line in the footer
    cv = D["cov"]; last = D["E"]["2026"]["st"][-1][8]
    ok(ev("document.querySelector('#cov').textContent").startswith(f"Coverage: {cv['editions']} editions (2015–2026), {cv['stages']} stages") and f"{cv['finishers']:,}".replace(",", ",") in ev("document.querySelector('#cov').textContent") and ev("document.querySelector('#cov').textContent").endswith("26 July 2026."), f"footer: it says what the data cover and when the last stage was ridden ({last})")
    # --- the selection bar at phone width: five buttons in one row, all of them visible and at least 24 px
    pm = br.new_context(viewport={"width": 390, "height": 844}); pp = pm.new_page(); pp.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar,adam-yates,simon-yates,carlos-rodriguez,pello-bilbao&t=visma-lease-a-bike&f=mountain"); pp.wait_for_selector(".kpi"); pp.evaluate("document.fonts.ready"); pp.wait_for_timeout(300)
    bx = pp.evaluate("['#lnk', '#help', '#ubtn', '#rbtn', '#clrall'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [s, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] })"); sw = pp.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    ok(len({b[2] for b in bx}) == 1 and all(b[3] >= 24 and b[4] >= 24 and b[1] >= 0 and b[1] + b[3] <= 390 for b in bx) and sw[0] <= sw[1], f"phone: Copy link, help, Undo, Redo and Clear all sit in one row inside the screen, each at least 24 x 24 px, with eight selections active {bx}")
    pm.close()

    # --- cross-edition panels: headline figures in context (D-62), field spread of all 12 Tours (D-63), who wins where (D-64), the stated bar scale (D-65)
    def ft(s):
        s = round(s); h, m, r = s // 3600, s % 3600 // 60, s % 60
        return f"{h}h {m:02d}′{r:02d}″" if h else f"{m}′{r:02d}″" if m else f"{r}″"
    def kv(y):
        e = E[str(y)]; dw = len({r[2] for r in e["st"] if r[1] < 4 and r[2] >= 0})
        return [e["wt"], e["gc"][1][2], round(e["km"], 1), round(e["km"] / (e["wt"] / 3600), 1), round(100 * e["f"] / e["s"], 1), e["nt"], e["dec"], e["lc"], dw]
    HW = [("slowest", "fastest"), ("widest", "narrowest"), ("longest", "shortest"), ("fastest", "slowest"), ("highest rate", "lowest rate"), ("most", "fewest"), ("latest", "earliest"), ("most", "fewest"), ("most", "fewest")]
    ordn = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
    def cap(k, y):
        v = [kv(z)[k] for z in YRS]; c = kv(y)[k]
        if min(v) == max(v): return f"same in all {len(YRS)} Tours"
        up = sum(q > c for q in v) + 1; dn = sum(q < c for q in v) + 1; eq = sum(q == c for q in v) - 1
        if eq > 1: return f"same in {eq} other Tours"
        near = up <= dn; r = up if near else dn
        return f"{'joint ' if eq else ''}{ordn(r) + ' ' if r > 1 else ''}{HW[k][0] if near else HW[k][1]} of {len(YRS)}"
    page.set_viewport_size({"width": 1440, "height": 900}); page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300); ev = page.evaluate
    CXQ = r"""(() => ({ n: document.querySelectorAll('.kpi').length, cx: document.querySelectorAll('.kpi .cx').length, gd: document.querySelectorAll('.kpi:last-child .cx').length,
        caps: [...document.querySelectorAll('.kpi em')].map(e => e.textContent), hid: [...document.querySelectorAll('.kpi em')].every(e => e.getAttribute('aria-hidden') === 'true'),
        strips: [...document.querySelectorAll('.kpi .cx')].map(c => ({ role: c.getAttribute('role'), label: c.getAttribute('aria-label'), h: c.offsetHeight, tip: c.dataset.tip,
          dots: [...c.querySelectorAll('span')].map(s => [s.className, s.getAttribute('style')]) })), cut: [...document.querySelectorAll('.kpi em')].filter(e => e.scrollWidth > e.clientWidth + 1).length }))()"""
    bad, badp, badc = [], [], []
    for y in YRS:
        ev(f"set(() => {{ S.y = {y} }})"); r = ev(CXQ); exp = [cap(k, y) for k in range(9)]
        if r["caps"] != exp: bad.append((y, [c for c, e in zip(r["caps"], exp) if c != e][:2]))
        for k, s in enumerate(r["strips"]):
            v = [kv(z)[k] for z in YRS]; lo, hi = min(v), max(v)
            ps = [float(re.search(r"left:calc\(5px \+ ([0-9.]+) \* \(100% - 10px\)\)", d[1]).group(1)) for d in s["dots"]]
            want = [(q - lo) / (hi - lo) if hi > lo else .5 for q in v]
            on = [i for i, d in enumerate(s["dots"]) if d[0] == "on"]
            if len(s["dots"]) != 12 or max(abs(a - b) for a, b in zip(ps, want)) > 6e-5 or on != [YRS.index(y)] or s["role"] != "img" or cap(k, y) not in s["label"] or s["h"] != 19: badp.append((y, k))
    ok(not bad and not badp and r["n"] == 10 and r["cx"] == 9 and r["gd"] == 0 and r["hid"],
       f"headline figures in context: nine of the ten tiles carry a strip of 12 dots placed by the figure, the yellow dot is the Tour shown, and the caption (rank, joint rank or 'same in N other Tours') matches the data in all 12 editions {bad[:2]} {badp[:3]}")
    r26 = None; ev("set(() => { S.y = 2026 })"); r26 = ev(CXQ)["caps"]
    ok(r26[0] == "fastest of 12" and r26[2] == "shortest of 12" and r26[3] == "fastest of 12" and r26[8] == "fewest of 12", f"headline figures in context: 2026 is the fastest, shortest Tour of the twelve and the one with the fewest different stage winners {r26}")
    page.hover(".kpi .cx"); page.wait_for_timeout(150); tpx = ev("[document.querySelector('#tip').textContent, document.querySelector('#tip').style.opacity]"); page.mouse.move(2, 2)
    ok("all 12 Tours" in tpx[0] and "From " in tpx[0] and "2026" in tpx[0] and tpx[1] == "1", f"headline figures in context: hovering a strip shows the range of the twelve Tours and this Tour's figure {tpx}")
    pk = page.context.new_page(); pk.set_viewport_size({"width": 390, "height": 844}); pk.goto(PAGE.as_uri()); pk.wait_for_selector(".kpi"); pk.evaluate("document.fonts.ready"); cut = []
    for y in YRS:
        pk.evaluate(f"set(() => {{ S.y = {y} }})"); cut.append(pk.evaluate("[...document.querySelectorAll('.kpi em')].filter(e => e.scrollWidth > e.clientWidth + 1).length"))
    ok(sum(cut) == 0, f"headline figures in context: at 390 px no caption is cut off in any of the 12 editions {cut}"); pk.close()
    ev("set(() => { S.y = 2023 })")

    def q7(s, p): h = (len(s) - 1) * p; lo = int(h); return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])
    SPX = r"""(() => { const sv = document.querySelector('#spxc svg'), tk = [...sv.querySelectorAll('.axis .tick')].map(t => [t.textContent, +/translate\(0,\s*([-0-9.]+)\)/.exec(t.getAttribute('transform'))[1]]);
        const cols = [...sv.querySelectorAll('g[data-y]')].map(g => ({ y: +g.dataset.y, label: g.getAttribute('aria-label'), base: +g.querySelector('line.wk').getAttribute('y1'), wk: +g.querySelector('line.wk').getAttribute('y2'), md: +g.querySelector('line.md').getAttribute('y1'),
          q3: +g.querySelector('rect.bx').getAttribute('y'), q1: +g.querySelector('rect.bx').getAttribute('y') + +g.querySelector('rect.bx').getAttribute('height'), dots: [...g.querySelectorAll('circle.pd')].map(c => [+c.dataset.id, +c.getAttribute('cy'), c.getAttribute('fill')]),
          tip: g.querySelector('rect.hit').dataset.tip, on: g.querySelector('rect').getAttribute('stroke') === '#FFE600', tab: g.getAttribute('tabindex'), role: g.getAttribute('role') }));
        return { tk, cols, label: sv.getAttribute('aria-label'), key: document.querySelector('#spxk').textContent, kh: getComputedStyle(document.querySelector('#spxk span:last-child')).visibility, naxes: sv.querySelectorAll('.axis').length, h: document.querySelector('#spx').getBoundingClientRect().height } })()"""
    sp = ev(SPX); top = len(sp["tk"]) - 1; pxh = (sp["tk"][0][1] - sp["tk"][-1][1]) / top; err = 0
    for c in sp["cols"]:
        s = [g[2] for g in E[str(c["y"])]["gc"]]; h = lambda yy: (c["base"] - yy) / pxh
        err = max(err, abs(h(c["wk"]) - s[-1] / 3600), abs(h(c["md"]) - q7(s, .5) / 3600), abs(h(c["q3"]) - q7(s, .75) / 3600), abs(h(c["q1"]) - q7(s, .25) / 3600))
    ok([c["y"] for c in sp["cols"]] == YRS and sp["naxes"] == 1 and [t[0] for t in sp["tk"]] == [f"{i} h" for i in range(top + 1)] and top >= max(E[str(y)]["gc"][-1][2] for y in YRS) / 3600 and err < .0003,
       f"field spread, 12 Tours: 12 columns in edition order on one shared scale of whole hours; the whisker ends at the last finisher and the box and median sit at the 25th, 50th and 75th percentiles (R-7) of the gaps, within {err * 3600:.1f} s")
    ok(all(c["tab"] == "0" and c["role"] == "button" and f"{c['y']}: " in c["label"] and "Median" in c["label"] and "last finisher" in c["label"] and f"{len(E[str(c['y'])]['gc'])} finishers" in c["tip"] for c in sp["cols"]) and sum(c["on"] for c in sp["cols"]) == 1 and next(c for c in sp["cols"] if c["on"])["y"] == 2023
       and all(str(y) in sp["label"] for y in YRS) and sp["kh"] == "hidden" and "winner to last finisher" in sp["key"] and "middle half" in sp["key"] and "median" in sp["key"],
       "field spread, 12 Tours: every column is a button with a text alternative and a tooltip, the Tour shown is marked, the chart has a text alternative, and the key explains bar, box and line")
    page.hover("#spxc g[data-y='2018'] rect.hit"); page.wait_for_timeout(150); sx = ev("document.querySelector('#tip').textContent"); page.mouse.move(2, 2)
    ok("2018" in sx and "Median" in sx and "Middle half" in sx and "Last" in sx, f"field spread, 12 Tours: hovering anywhere in a column shows its figures {sx[:80]}")
    page.click("#spxc g[data-y='2018'] rect.hit"); e1 = ev("S.y"); page.focus("#spxc g[data-y='2019']"); page.keyboard.press("Enter"); e2 = ev("S.y")
    ok(e1 == 2018 and e2 == 2019 and ev("document.querySelector('.tab[aria-pressed=\"true\"]').dataset.y") == "2019", f"field spread, 12 Tours: a click or Enter on a column shows that Tour {e1} {e2}")
    page.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    Rn = ev("R"); jv, tp_ = Rn.index("Jonas Vingegaard"), Rn.index("Tadej Pogacar"); sp = ev(SPX); top = len(sp["tk"]) - 1; pxh = (sp["tk"][0][1] - sp["tk"][-1][1]) / top; derr = 0; cnt = []
    for c in sp["cols"]:
        want = {}
        for pid in (jv, tp_):
            for k, g in enumerate(E[str(c["y"])]["gc"]):
                if g[0] == pid: want[pid] = g[2] / 3600
        got = {d[0]: (c["base"] - d[1]) / pxh for d in c["dots"]}; cnt.append(len(got))
        if set(got) != set(want): derr = 99
        else: derr = max([derr] + [abs(got[i] - want[i]) for i in want])
    cols2 = ev(f"[pcol({jv}), pcol({tp_})]")
    ok(derr < .02 and sum(cnt) == sum(1 for y in YRS for pid in (jv, tp_) if any(g[0] == pid for g in E[str(y)]["gc"])) and len({d[2] for c in sp["cols"] for d in c["dots"]}) == 2 and {d[2] for c in sp["cols"] for d in c["dots"]} == set(cols2) and sp["kh"] == "visible",
       f"field spread, 12 Tours: each pinned rider is a dot at his own gap in every Tour he finished, in his own colour (none where he did not finish), within {derr * 3600:.0f} s {cnt}")
    hs = []
    for q in ("", "?y=2015", "?y=2023&r=jonas-vingegaard,tadej-pogacar,adam-yates,simon-yates"):
        page.goto(PAGE.as_uri() + q); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(200); hs.append(ev("Math.round(document.querySelector('#spx').getBoundingClientRect().height * 10) / 10"))
    ok(len(set(hs)) == 1, f"field spread, 12 Tours: the panel keeps its height whatever the edition or the number of pinned riders {hs}")

    wins = {}; first = {}
    for y in YRS:
        for r in E[str(y)]["st"]:
            if r[1] < 4 and r[2] >= 0: wins.setdefault(r[2], [0, 0, 0, 0])[r[1]] += 1; first.setdefault(r[2], y * 100 + r[0])
    order = sorted(wins, key=lambda i: (-sum(wins[i]), first[i])); WWD = r"""(() => ({ label: document.querySelector('#pg-w .pgl').textContent, dis: [...document.querySelectorAll('#pg-w button')].map(b => b.getAttribute('aria-disabled')), n: document.querySelector('#wwn').textContent,
        rows: [...document.querySelectorAll('#wwr .ww:not([aria-hidden])')].map(r => ({ name: r.querySelector('.nm').textContent, tot: +r.querySelector('.tot').textContent, sq: [0, 1, 2, 3].map(k => r.querySelectorAll('.sq i.t' + k).length), dim: r.querySelectorAll('.sq i.dim').length, pr: r.getAttribute('aria-pressed'), no: !!r.querySelector('.sq .no'), lab: r.getAttribute('aria-label'), sel: r.classList.contains('sel') })),
        hs: [...document.querySelectorAll('#wwr .ww')].map(r => Math.round(r.getBoundingClientRect().height)), ph: document.querySelectorAll('#wwr .ww[aria-hidden]').length, h: Math.round(document.querySelector('#ww').getBoundingClientRect().height * 10) / 10,
        doc: document.documentElement.scrollHeight, leg: [...document.querySelectorAll('#wwl .lg')].map(b => [b.textContent.trim(), b.getAttribute('aria-pressed')]) }))()"""
    page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    nw = len(order); w1 = ev(WWD); names = []; seen = []; allr = []
    for k in range(-(-nw // 10)):
        w = ev(WWD); seen.append(w); allr += w["rows"]; page.evaluate("document.querySelector('[data-pg=\"w:next\"]').click()")
    ok(nw == len(allr) and [r["name"] for r in allr] == [Rn[i] for i in order] and all(r["tot"] == sum(wins[i]) and r["sq"] == wins[i] for r, i in zip(allr, order)) and w1["label"] == f"Riders 1–10 of {nw}" and sum(r["tot"] for r in allr) == sum(1 for y in YRS for r in E[str(y)]["st"] if r[1] < 4 and r[2] >= 0),
       f"who wins where: {nw} riders listed, most wins first (equal totals by first win), each row has one square per stage win in the terrain colour, and the totals add up to all individual stage wins of the 12 Tours")
    ok(len({s["h"] for s in seen}) == 1 and len({s["doc"] for s in seen}) == 1 and all(len(set(s["hs"])) == 1 for s in seen) and seen[0]["dis"] == ["true", "true", "false", "false"] and seen[-1]["dis"] == ["false", "false", "true", "true"] and seen[0]["ph"] == 0 and seen[-1]["ph"] == 10 - (nw % 10 or 10),
       f"who wins where: through all {len(seen)} pages the panel, every row and the whole document keep one size, and the first and last buttons disable at the ends {sorted({s['h'] for s in seen})} {sorted({h for s in seen for h in s['hs']})}")
    ev("set(() => { S.tf = 2 })"); page.wait_for_timeout(100); m1 = ev(WWD); mt = sorted([i for i in wins if wins[i][2]], key=lambda i: (-wins[i][2], -sum(wins[i]), min([y * 100 + r[0] for y in YRS for r in E[str(y)]["st"] if r[2] == i and r[1] == 2])))
    ok(m1["rows"][0]["name"] == Rn[mt[0]] and m1["rows"][0]["tot"] == wins[mt[0]][2] and [r["name"] for r in m1["rows"]] == [Rn[i] for i in mt[:10]] and m1["label"] == f"Riders 1–10 of {len(mt)}" and all(r["dim"] == r["sq"][0] + r["sq"][1] + r["sq"][3] for r in m1["rows"]) and ["Mountain", "true"] in m1["leg"] and len(m1["leg"]) == 4 and m1["n"] == f"{len(mt)} riders won a mountain stage",
       f"who wins where: choosing Mountain ranks riders by mountain wins, fades the other squares and says how many riders won one {m1['n']}")
    ev("set(() => { S.tf = 4 })"); m4 = ev(WWD); ev("set(() => { S.tf = -1 })")
    ok(m4["rows"] == [] and m4["n"] == "Team time trials have no individual winner." and m4["dis"][2] == "true", "who wins where: team time trials have no individual winner, so the list says so instead of showing rows")
    page.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,joao-almeida"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300); p1 = ev(WWD); page.evaluate("document.querySelector('[data-pg=\"w:next\"]').click()"); p2 = ev(WWD)
    ok([r["name"] for r in p1["rows"][:2]] == ["Jonas Vingegaard", "João Almeida"] and [r["name"] for r in p2["rows"][:2]] == ["Jonas Vingegaard", "João Almeida"] and len(p1["rows"]) == 12 and p1["rows"][1]["no"] and p1["rows"][1]["tot"] == 0 and p1["rows"][0]["pr"] == "true" and p1["rows"][2]["pr"] == "false" and p1["rows"][0]["sel"]
       and p1["label"] == f"Other riders 1–10 of {nw - 1}" and p2["rows"][2]["name"] != p1["rows"][2]["name"] and p1["h"] == p2["h"] and "no stage win" in p1["rows"][1]["lab"],
       f"who wins where: pinned riders stay at the top of every page, also one without a stage win, and are marked as pressed {[r['name'] for r in p1['rows'][:3]]} {p1['label']}")
    page.focus("#wwr .ww:nth-child(4)"); nm4 = ev("document.activeElement.querySelector('.nm').textContent"); page.keyboard.press("Enter"); s4 = ev("S.sel.length")
    page.hover("#wwr .ww:nth-child(3) .sq i"); page.wait_for_timeout(150); qx = ev("document.querySelector('#tip').textContent"); page.mouse.move(2, 2)
    ok(s4 == 3 and ev("document.querySelector('#wwr .ww[aria-pressed=\"true\"]') !== null") and re.search(r"20\d\d · stage \d+", qx) and (" to " in qx or "circuit" in qx), f"who wins where: Enter pins the focused rider ({nm4}); hovering a square names the Tour, the stage and the towns {qx[:70]}")
    ev("set(() => { S.sel = []; S.tm = [...used].slice(0, 1) })"); mt_ = ev(WWD); tn_ = ev("S.tm[0]")
    ok(mt_["rows"] and all(ev(f"[...RP[{[i for i in range(len(Rn)) if Rn[i] == r['name']][0]}]].includes({tn_})") for r in mt_["rows"]) and "team filter on" in mt_["n"], f"who wins where: a team chosen in the selection bar keeps only riders who raced for it {mt_['n']}")
    ev("set(() => { S.tm = [] })")
    page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(200); sc = []
    for k, a in enumerate((10, 20, 150)):
        sc.append(ev("document.querySelector('#gcv .gsc').textContent")); exp = "full width +" + ft(E["2023"]["gc"][a - 1][2])
        if exp not in sc[-1]: sc[-1] = (sc[-1], exp)
        page.evaluate("document.querySelector('[data-pg=\"c:next\"]').click()") if k == 0 else page.evaluate("document.querySelector('[data-pg=\"c:last\"]').click()")
    ok(all(isinstance(s, str) and s.startswith("Gap to the winner") for s in sc), f"final classification: the line above the rows states what the bar shows and its full width on every page {sc}")

    # --- course profile of the 12 Tours (D-66)
    CPQ = r"""(() => ({ rows: [...document.querySelectorAll('#cpr .cp')].map(r => ({ y: +r.dataset.y, on: r.classList.contains('on'), pr: r.getAttribute('aria-pressed'), lab: r.getAttribute('aria-label'), tab: r.getAttribute('tabindex'), role: r.getAttribute('role'),
        cells: [...r.querySelectorAll('.cells i')].map(c => [+c.className.match(/t(\d)/)[1], c.classList.contains('nw'), c.classList.contains('dim'), c.querySelectorAll('u').length, c.dataset.tip, c.querySelector('u') ? c.querySelector('u').style.background : null]) })),
        key: getComputedStyle(document.querySelector('#cpk span')).visibility, h: Math.round(document.querySelector('#cp').getBoundingClientRect().height * 10) / 10, rh: [...document.querySelectorAll('#cpr .cp')].map(r => Math.round(r.getBoundingClientRect().height)),
        leg: [...document.querySelectorAll('#cpl .lg')].map(b => [b.textContent.trim(), b.getAttribute('aria-pressed')]) }))()"""
    page.goto(PAGE.as_uri() + "?y=2023"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300); c0 = ev(CPQ); badr = []
    for row in c0["rows"]:
        st = E[str(row["y"])]["st"]; rest = E[str(row["y"])]["rest"]
        if [c[0] for c in row["cells"]] != [r[1] for r in st] or [i + 1 for i, c in enumerate(row["cells"]) if c[1]] != sorted(rest[0] + 1 if k == 0 else rest[1] + 1 for k in (0, 1)) or any(f"stage {r[0]}" not in c[4] or f"{row['y']}" not in c[4] for r, c in zip(st, row["cells"])): badr.append(row["y"])
    ok([r["y"] for r in c0["rows"]] == YRS and not badr and all(len(r["cells"]) == 21 for r in c0["rows"]) and sum(r["on"] for r in c0["rows"]) == 1 and c0["rows"][YRS.index(2023)]["on"] and all(r["role"] == "button" and r["tab"] == "0" and f"{r['y']}: 21 stages" in r["lab"] for r in c0["rows"]) and c0["key"] == "hidden" and len(c0["leg"]) == 5,
       f"course profile: one row per Tour in order, one cell per stage coloured by its terrain, a gap after each rest day, a tooltip on every cell and a button with a text alternative per row {badr}")
    ok(len(set(c0["rh"])) == 1, f"course profile: every row has the same height {sorted(set(c0['rh']))}")
    Rn = ev("R"); jv, tp_ = Rn.index("Jonas Vingegaard"), Rn.index("Tadej Pogacar"); page.goto(PAGE.as_uri() + "?y=2023&r=jonas-vingegaard,tadej-pogacar"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300); c1 = ev(CPQ); col = ev(f"[pcol({jv}), pcol({tp_})]"); badd = []
    for row in c1["rows"]:
        for r, c in zip(E[str(row["y"])]["st"], row["cells"]):
            want = r[1] < 4 and r[2] in (jv, tp_)
            if want != (c[3] == 1) or (want and c[5].replace(" ", "") != "rgb(%d,%d,%d)" % tuple(int(col[(jv, tp_).index(r[2])][k:k + 2], 16) for k in (1, 3, 5))): badd.append((row["y"], r[0]))
    nwin = sum(1 for y in YRS for r in E[str(y)]["st"] if r[1] < 4 and r[2] in (jv, tp_))
    ok(not badd and sum(c[3] for r in c1["rows"] for c in r["cells"]) == nwin and c1["key"] == "visible" and c1["h"] == c0["h"] and all("Won by pinned riders" in r["lab"] for r in c1["rows"] if any(c[3] for c in r["cells"])),
       f"course profile: a dot in the rider's own colour marks exactly the {nwin} individual stages won by the two pinned riders, and the panel keeps its height {badd[:3]}")
    ev("set(() => { S.tf = 2 })"); c2 = ev(CPQ); nm_ = sum(1 for y in YRS for r in E[str(y)]["st"] if r[1] == 2)
    ok(sum(c[2] for r in c2["rows"] for c in r["cells"]) == 252 - nm_ and all(c[2] == (c[0] != 2) for r in c2["rows"] for c in r["cells"]) and ["Mountain", "true"] in c2["leg"], f"course profile: choosing Mountain fades every other cell ({252 - nm_} of 252) and presses its legend button")
    ev("set(() => { S.tf = -1 })"); page.click("#cpr .cp[data-y='2019']"); y1 = ev("S.y"); page.focus("#cpr .cp[data-y='2020']"); page.keyboard.press("Enter"); y2 = ev("S.y")
    page.hover("#cpr .cp[data-y='2015'] .cells i:first-child"); page.wait_for_timeout(150); cx_ = ev("document.querySelector('#tip').textContent"); page.mouse.move(2, 2)
    ok(y1 == 2019 and y2 == 2020 and "2015 · stage 1" in cx_ and "km" in cx_ and "Winner" in cx_, f"course profile: a click or Enter on a row shows that Tour; hovering a cell names the stage, its towns, length and winner {y1} {y2} {cx_[:90]}")

    # ---- 4. layout and accessibility
    for w, h in ((1440, 900), (768, 1024), (390, 844)):
        page.set_viewport_size({"width": w, "height": h}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.mouse.move(1, 1); page.wait_for_timeout(300)
        ov = page.evaluate(OVERFLOW); ok(ov["sw"] <= ov["cw"] + 1 and ov["bsw"] <= ov["cw"] + 1 and not ov["out"], f"{w} px: no horizontal scroll, nothing pokes out of the viewport {ov}")
        sm = page.evaluate(SMALL); ok(not sm, f"{w} px: every text is at least 12 px {sm[:4]}")
        ct = page.evaluate(CONTRAST); low = list(ct["low"])
        if ct["pix"]:
            low += pixel_contrast(page, ct["pix"]); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.mouse.move(1, 1); page.wait_for_timeout(300)
        ok(not low and ct["n"] > 200, f"{w} px: WCAG AA contrast on {ct['n']} text elements ({len(ct['pix'])} over gradients measured on real pixels, {ct['skipped']} disabled or transparent skipped) {low[:4]}")
        tg = page.evaluate(TARGETS); ok(not tg, f"{w} px: every interactive target is at least 24 x 24 px (WCAG 2.2, 2.5.8) {len(tg)} {tg[:4]}")
        tkb = page.evaluate("(() => { const b = [...document.querySelectorAll('#hml .gk b')].map(e => e.getBoundingClientRect()), g = document.querySelector('#hml .gl').getBoundingClientRect(); return {gaps: b.slice(1).map((r, i) => r.left - b[i].right), inside: b.every(r => r.left >= g.left - 1 && r.right <= g.right + 1)} })()")
        ok(min(tkb["gaps"]) >= 2 and tkb["inside"], f"{w} px: the heatmap legend labels do not overlap (smallest gap {min(tkb['gaps']):.1f} px) and stay inside the legend")
        mpv = page.evaluate(MAPV)
        ok(mpv["sw"] <= mpv["aw"] + .5 and abs(mpv["sc"] - 1) < .005 and (mpv["side"] if w >= 1000 else mpv["below"]), f"{w} px: the route map is drawn at 1:1 (its text is not rescaled) and sits {'beside' if w >= 1000 else 'above'} the stage list {mpv}")
        page.mouse.move(1, 1)
        if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True); page.screenshot(path=str(SHOTS / f"page_{w}.png"), full_page=True)
        if w == 390:
            bad = []
            for y in YRS:
                page.evaluate(f"document.querySelector('.tab[data-y=\"{y}\"]').click()"); o2 = page.evaluate(OVERFLOW)
                if o2["sw"] > o2["cw"] + 1 or o2["bsw"] > o2["cw"] + 1 or o2["out"]: bad.append((y, o2["sw"], o2["out"][:1]))
            ok(not bad, f"390 px: no horizontal scroll or overflow in any of the 12 editions (the widest team blocks and the route map included) {bad}")
    # --- reflow at 320 px (WCAG 1.4.10): nothing scrolls sideways, and the panels and pagers keep their size from page to page
    page.set_viewport_size({"width": 320, "height": 640}); page.goto(PAGE.as_uri() + "?y=2022&r=jonas-vingegaard,sepp-kuss"); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.wait_for_timeout(300)
    ov = page.evaluate(OVERFLOW); sz = set()
    for _ in range(4):
        sz.add(tuple(page.evaluate("['#gcv', '#pg-c', '#pg-r', '#hm'].map(s => Math.round(document.querySelector(s).getBoundingClientRect().height))"))); page.evaluate("document.querySelector('[data-pg=\"c:next\"]').click(); document.querySelector('[data-pg=\"r:next\"]').click()")
    ok(ov["sw"] <= ov["cw"] + 1 and ov["bsw"] <= ov["cw"] + 1 and not ov["out"] and len(sz) == 1, f"320 px: no horizontal scroll, and the classification, the rider list and both pagers keep the same size on every page {ov['sw']} {ov['cw']} {sorted(sz)}")
    # ---- 4b. more screens, constant selection bar, focus never hidden, classic scrollbars
    for w, h in ((1440, 900), (768, 1024), (390, 844), (1280, 720), (1366, 768), (1920, 1080), (2560, 1440)):
        page.set_viewport_size({"width": w, "height": h}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready"); page.mouse.move(1, 1); page.wait_for_timeout(250)
        if w in (1280, 1366, 1920, 2560):
            ov = page.evaluate(OVERFLOW); sm = page.evaluate(SMALL); cb = page.evaluate(CHARTS); mv = page.evaluate(MAPV)
            ok(ov["sw"] <= ov["cw"] + 1 and ov["bsw"] <= ov["cw"] + 1 and not ov["out"] and not sm and not cb and mv["sw"] <= mv["aw"] + .5 and abs(mv["sc"] - 1) < .005, f"{w} x {h}: no horizontal scroll, text at least 12 px, every chart inside its card, route map drawn at 1:1 {ov['out'][:2]} {sm[:2]} {cb[:2]} {mv}")
        bar = page.evaluate(BAR)
        ok(all(b == bar[0] for b in bar) and bar[0][3], f"{w} x {h}: the sticky header and the selection bar keep one height and the page does not move while 0 to 6 riders are pinned {bar[0]} -> {bar[-1]}")
        if w in (1440, 390): bad = sweep(page); ok(not bad, f"{w} x {h}: with six riders pinned, walking backwards with Shift+Tab never leaves the focused element under the sticky bars (WCAG 2.2, 2.4.11) {bad[:3]}")
        page.evaluate("document.querySelector('#clrall').click()")
    br2 = pw.chromium.launch(ignore_default_args=["--hide-scrollbars"])
    for w, h in ((1440, 900), (1280, 720), (390, 844)):
        p3 = br2.new_page(viewport={"width": w, "height": h}); p3.goto(PAGE.as_uri()); p3.wait_for_selector(".kpi"); p3.evaluate("document.fonts.ready"); p3.wait_for_timeout(300)
        sbw = p3.evaluate("innerWidth - document.documentElement.clientWidth"); ov = p3.evaluate(OVERFLOW); cb = p3.evaluate(CHARTS); mv = p3.evaluate(MAPV)
        ok(sbw >= 10 and ov["sw"] <= ov["cw"] + 1 and not ov["out"] and not cb and mv["sw"] <= mv["aw"] + .5 and abs(mv["sc"] - 1) < .005, f"{w} x {h} with a classic {sbw}-px scrollbar: no horizontal scroll, every chart inside its card, route map at 1:1 {ov['out'][:2]} {cb[:2]} {mv}")
        p3.close()
    br2.close(); page.set_viewport_size({"width": 1440, "height": 900}); page.goto(PAGE.as_uri()); page.wait_for_selector(".kpi"); page.evaluate("document.fonts.ready")
    page.keyboard.press("Tab"); fo = page.evaluate("(() => { const cs = getComputedStyle(document.activeElement); return [document.activeElement.tagName, cs.outlineStyle, parseFloat(cs.outlineWidth)] })()")
    ok(fo[1] != "none" and fo[2] >= 2, f"keyboard focus is visible (outline {fo})")
    ok(page.evaluate("document.querySelectorAll('[tabindex]:not([tabindex=\"0\"]):not([tabindex=\"-1\"])').length") == 0, "no positive tabindex values")
    ok(page.evaluate("[...document.querySelectorAll('svg:not([aria-hidden=\"true\"])')].filter(s => !s.getAttribute('aria-label') && !s.querySelector('title')).length") == 0, "every informative SVG chart has a text alternative")
    ok(page.evaluate("[...document.querySelectorAll('button')].filter(b => !(b.textContent.trim() || b.getAttribute('aria-label'))).length") == 0, "every button has an accessible name")
    br.close()

print(f"{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
