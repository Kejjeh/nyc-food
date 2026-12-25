# Agent guide

## What this is

The family's front door: a static site (`docs/`, GitHub Pages at kejjeh.github.io/nyc-food/) with
one page per NYC neighborhood (2020 NTA) and a landing page linking every site. Python 3.13 standard
library (`hub/`). It reads only what the other sites already publish (nyc-deals `links.json` and
`data.json`, nyc-eats `data/restaurants.json`, nyc-restaurants `data/venues.json`, each omakase cuisine's
`data.json`) and regroups it; it scores nothing and **never calls Google** (ADR 0001).
**Current state: built.** Read `HANDOFF.md` for what's next.

## Commands (verified from repo root)

```bash
pip install -r requirements.txt          # pytest only
python -m pytest -q                      # ~0.2s, offline. Expect: 45 passed
python -m hub build                      # network, free: kejjeh.github.io -> docs/
python -m hub build --local ..           # offline: reads ../<repo>/docs/... (repo-named checkouts)
python -m hub build --check              # build and print the report, write nothing
python -m http.server -d docs 8000       # view; file:// can't fetch places.json
```

## Architecture map

| File | Role |
|---|---|
| `hub/sources.py` | Fetch + shape-check every published file; required vs optional (`EXTRAS`) |
| `hub/build.py` | Place each row in an NTA; per-site sections; `places` index |
| `hub/profiles.py` | One restaurant page per place_id (per-site blocks) and the search index (ADR 0002) |
| `docs/search.js`, `docs/place.js` | The search box and the restaurant page; pure parts tested under node (`tests/test_js.py`) |
| `docs/vendor/leaflet-1.9.4/` | Copied unchanged from nyc-deals (keep identical) |
| `hub/family_index.py` | Every badge in one small file for all six sites, `docs/family.json` (ADR 0003) |
| `hub/render.py` | Static HTML; escaping (`esc`), origin check (`safe_url`), CSP, `ASSET_V` |
| `hub/geo.py` | Point-in-polygon over `data/geo/nyc_nta_2020.geojson` (copied from nyc-deals/omakase) |
| `hub/__main__.py` | CLI; writes only changed files; removes pages of vanished neighborhoods; shrink guard |
| `config/sites.json` | Hand-maintained site cards on the landing page (`needs` hides a card until its index exists) |
| `docs/family.js` | Copied identically from nyc-deals (keep every copy byte-identical) |
| `docs/hub.js`, `docs/hub.css` | Neighborhood filter and `#place=` jump/highlight; styles |
| `docs/index.html`, `docs/n/*/`, `docs/p/`, `docs/search.json`, `docs/places.json`, `docs/family.json`, `docs/neighborhoods.json` | **Generated.** Never hand-edit |
| `.github/workflows/build.yml` | Daily build + commit of `docs/` |

## Conventions and gotchas

- **Rankings are never combined** (nyc-deals owner decision 2026-11-22): per-site sections in the site's
  own order, other sites as "Elsewhere" badges. Cuisine ranks are numbered like nyc-deals' badges.
- **Join key is the Google place_id**; an omakase row with `google_trusted: false` carries none.
- `docs/places.json` is the hub's extra index for family.js (`{site, places: {pid: {label, hood}}}`).
- `docs/family.json` is every badge of links.json, grades.json and places.json in one packed file, what `family.js`
  reads on all six sites (`hub/family_index.py`, ADR 0003). The build prints how many places it holds.
- New cuisine lists appear automatically once nyc-deals' `links.json` names them.
- Closed rows are left out and counted; unplaceable rows are counted. Read the build report.
- A required source failing stops the build (exit 2); a >20% smaller place index stops it (exit 3).
  Don't bypass with `--allow-shrink` unless the drop is real.
- Bump `ASSET_V` in `render.py` when `hub.css`, `hub.js`, `search.js`, `place.js` or `family.js` changes.
- **Do not read into context:** `data/geo/nyc_nta_2020.geojson`, `docs/places.json`, `docs/family.json`, `docs/n/`, `docs/p/d/`, `docs/search.json`, `docs/vendor/`.

## Check your work end to end

Run the `verify` skill first (`node .claude/skills/verify/verify.mjs`, ~3 s, offline): it runs the real
build on made-up sites, then opens the real pages and uses them. Expect `VERIFY PASSED`. What to build, how
it should look and what is worth protecting: `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/SECURITY.md`.

## Before you finish any task

1. `python -m pytest -q` -> `45 passed` (more if you added tests).
2. `python -m hub build --check` (or `--local ..`) exits 0; read the report.
3. `git diff --stat` -> only intended files plus generated `docs/`.

## Lessons from past mistakes

When a review finds a mistake that could happen again, the fix PR adds a test for it. If a test can't catch it, the PR adds one line here instead. Keep this list short, and drop a line once a test covers it.

- A load that fails must say it failed. A swallowed error here made two functions call each other without end and froze the tab (#6).
- When a new kind of section is added, check every count that sums "all sections except". Happy hours were counted as ranked (#7).
- This hub reads other sites' files. When one changes shape, teach the hub both shapes and merge that first (#10).
