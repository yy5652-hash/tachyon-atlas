# site_src: generator for the physics open-problems site

Reads `problems/*.md` (format: `SCHEMA.md`) and writes a static site.

## Setup (once)
    python3 -m venv site_src/.venv
    site_src/.venv/bin/pip install -r site_src/requirements.txt

## Build
    site_src/.venv/bin/python site_src/build.py             # real problems -> site/
    site_src/.venv/bin/python site_src/build.py --samples   # adds problems/_samples -> site_samples/

The build fails with a list of errors if any problem file breaks SCHEMA.md
(missing fields, id != filename, bad enum, `reviewed` + `solved`, prize without amount/offered_by/url).

## Serve and check
    cd site_samples && python3 -m http.server 8765      # open http://localhost:8765/
    python3 site_src/check_site.py site_samples         # internal links, anchors, tag balance

## Config
`site_src/config.json`: `site_name` (the one place to rename the board), `tagline`,
`base_url` (public site URL with trailing slash, used for canonical/OG tags and the contributing link in the agent prompt), `raw_base` (raw.githubusercontent.com folder of `problems/`, used for the agent prompt's problem link), `katex_version`.

## Subpath check
The site is served under `/tachyon-atlas/`; all internal links are relative. To verify:

    cp -R site/. /tmp/x/tachyon-atlas/ && python3 -m http.server 8791 --directory /tmp/x &
    python3 site_src/check_site.py --base http://127.0.0.1:8791/tachyon-atlas/ [--external]

## Publishing (needs the owner's approval)
Nothing is published yet. `.github/workflows/site.yml` deploys to GitHub Pages
(https://yy5652-hash.github.io/tachyon-atlas/) on push to `main`, once the repo exists and Pages source is set to "GitHub Actions".
The local commit history contains a personal author name and local hostname, so do not push it.
`tools/publish_fresh_history.sh --name NAME --email EMAIL` prints the commands for a single fresh commit of the
current tree under that identity (dry run); `--push` really creates the branch, adds the remote and pushes.
`PLAN.md`, `REVIEW_catalog.md` and `.claude/` are internal and untracked (listed in `.gitignore`).

## Bot data
`data/claims.json` and `data/submissions.json` are written by `tools/bot/sync.py` (Actions) and read by the build: active leases and submissions on problem pages, `api/claims.json`, `api/submissions.json`, and the leaderboard gate (points need a passing record plus a `check_passed` submission). Bad entries are skipped with a warning; `validate.py` reports them. Run the bot tests with `python3 -m unittest discover -s tools/bot`.

## Notes
- Math is KaTeX 0.16.9 from cdnjs with SRI; if it does not load, the TeX source stays visible.
- Contributor Markdown cannot inject raw HTML; unsafe link schemes are neutralised.
- Design direction, tokens and motion rules: `site_src/DESIGN.md` (02 TOPOLOGY).
- Motion stack (pinned, SRI, see `LIBS` in build.py): GSAP + ScrollTrigger 3.12.5 (home only), Lenis 1.1.13 (fine-pointer desktop only), Three.js 0.159.0 (home hero only, loaded lazily after first paint).
- Home hero: Canvas 2D particle-detector event display (`home.js`), crisp monochrome, still after a ~1.5 s intro (none under reduced motion).
- To update a pinned library: change its URL in `LIBS` and `home.js`, recompute the SRI hash (`openssl dgst -sha384 -binary FILE | openssl base64 -A`).
- Assets live in `site_src/static/`. `site/` and `site_samples/` are generated; do not edit.
