# Security and privacy

Scope: a static page published on a portfolio or GitHub, plus a data pipeline that runs on the owner's machine.

## For visitors of the page
- **No network requests.** The standalone page carries a Content-Security-Policy with `default-src 'none'`, `connect-src 'none'`, `form-action 'none'`, `object-src 'none'`, `base-uri 'none'`, `img-src data:`, `font-src data:` and a list of the SHA-256 hashes of its inline scripts (no `unsafe-eval`, no `unsafe-inline` for scripts). Styles may be inline, because the SVG and the CSS variables need it; scripts may not. A `no-referrer` policy is set.
- D3, the data and the six typeface files (Barlow and Barlow Condensed, subset) are inlined, with no CDN, no Google Fonts and no analytics. Tests check the hashes, the policy and the absence of external references (`tests/run_tests.py`, group 4), and the browser test records every request and every console error the page makes while all 12 editions and all 681 rider cards are opened (`tests/smoke_dashboard.py`).
- **Read only.** The page builds and offers no file: no download and no export (D-68). Its one write is the *Copy link* button, which puts the address of the current view on the clipboard when it is pressed.
- No cookies and no browser storage. No inline event handlers. Text that comes from data passes through an escaping helper before it is written into the page.
- The standalone page is about 700 KB, so it works from a file, from GitHub Pages or from an attachment, with nothing to install.

## For the people in the data
- The page shows no ages, no birth dates and no nationalities. The active build reads none of them: the only raw table that held birth dates (the 2025 rider list) now sits in the parked, git-ignored `archive/stage_level_v3/data/`, and `dashboard/data.js` is tested for their absence.
- Abandonments are not shown. If they are added, they will be coarse aggregated categories only, with no injury or illness detail (health data, GDPR art. 9).
- Names, teams, finishing positions and times are public sporting results.

## For the owners of the source data
- Raw third-party tables are git-ignored and left out of `--public` packages (tested). The small attributed extracts in `data/derived/` are the only third-party-derived tables meant for publication. What the page itself embeds (the full final classification) was decided by the owner (D-19).
- The local fetch (`tools/ltd_fetch_since_2015.py`, for the parked layer) makes you accept a notice, is throttled to three requests at a time, requests only 2015 onwards and the individual stage ranking, and writes a SHA-256 manifest.

## Integrity
- Original inputs are read-only with SHA-256 sums (`../00_originais_imutaveis/`, when present). Every release carries `SHA256SUMS.txt`, verified after extraction; zips are deterministic. Verify a download with `sha256sum -c SHA256SUMS.txt`.
- The shipped fonts are rebuilt by `tools/subset_fonts.py`, which records the SHA-256 of the original files; `dashboard/data.js` is rebuilt by `src/build_core.py` and a test checks that the rebuild is byte-identical.
- Two packaging modes (`tools/package_release.py`): the default **checkpoint** holds everything, including private raw tables, and must stay private; `--public` drops what `.gitignore` lists.

## Accessibility is part of the checks
Keyboard operation, visible focus, contrast and target size are tested in a real browser (decision D-26). They are listed here because an inaccessible control is also a failure to protect people who cannot use a pointer.

## Reporting
Contact the repository owner, Rúben Duarte Reis, privately by email (rubenduartereis@gmail.com) about a vulnerability or a data-rights concern (for example, a request to correct or remove a name). Please do not open a public issue for a vulnerability.
