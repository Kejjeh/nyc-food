# 0002. One search box and one page per restaurant, keyed by place_id

Date: 2026-12-10. Status: accepted (owner asked for both, 2026-12-10).

## Context

The hub was a front door by neighborhood only. To learn everything the family knows about one
restaurant (its stars, health grade, happy hour, rankings, awards, Restaurant Week) you had to
visit up to six sites. Every site already publishes the Google place_id, so the hub can join them.

## Decision

- **Search** (`docs/search.json`, `docs/search.js`): one row per restaurant on any site, with its
  neighborhood, cuisine and a few short tags from each site's own figures. It is fetched on first use
  (0.4 MB, 0.18 MB gzipped, stored by column since 2026-12-25) and searched in the browser: name matches first, then cuisine,
  neighborhood and tag words ("michelin queens"; not ratings, ranks or health grades); ties go to the place more of the family lists. Rows with no place_id (an
  untrusted Google match, a roster venue sharing one) link to their own site instead of a page.
- **Restaurant page** (`docs/p/?id=<place_id>`, `docs/place.js`): one block per site, each with that
  site's own numbers and a link back to it, plus a map pin (Leaflet vendored identically from nyc-deals,
  OpenStreetMap tiles) and links to Google Maps and OpenStreetMap. No combined score (nyc-deals' owner
  rule of 2026-11-22). Restaurant Week says whether the place was in the latest season and whether that
  season is over, judged in the browser on the day.
- **Rendered in the browser from 256 JSON shards** (`docs/p/d/<xx>.json`, FNV-1a of 8 characters of the place_id, which
  is all a search result carries: `p/?k=<key>` opens the page and then shows its `?id=` address),
  not ten thousand static pages: a changed score rewrites a few shards, not thousands of files. The
  price is that the restaurant page needs JavaScript; the neighborhood pages still work without it.
- **Inputs are unchanged in kind** (ADR 0001): only files the sites publish. The health-grades site's
  `data/places.json` is read, optionally, for grade and inspection dates. No Google call.
- Neighborhood pages link each restaurant's name to its page; the label pill links to the site.
  Happy hours now get their own section on the neighborhood pages.

## Consequences

The pages are only as fresh as the daily build. A place_id that a site drops disappears from its page
the next day; an old link then says no site lists it.
