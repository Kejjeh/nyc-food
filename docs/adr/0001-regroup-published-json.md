# 0001. The hub regroups what the sites publish; it scores nothing and calls nothing billed

Date: 2026-12-08. Status: accepted.

## Context

The family has five sites (NYC Eats, the award roster and Restaurant Week in nyc-restaurants,
the cuisine rankings in omakase, NYC Deals), each with its own list, order and refresh schedule.
The owner wanted a front door that belongs to none of them: one page per neighborhood.

## Decision

- **Inputs are only the files the sites already serve** on kejjeh.github.io: nyc-deals'
  `links.json` (which also names every cuisine list) and `data.json`, NYC Eats'
  `data/restaurants.json`, the roster's `data/venues.json`, and each cuisine's `data.json`.
  No Google call, no key, no read of another repo's private data. Optional indexes in the same
  shape family.js merges (health grades) add badges once published.
- **Neighborhood = 2020 NTA**, from coordinates (place_id's NYC Eats coordinates, then the
  roster's), else the row's own NTA code (omakase) or NTA name (nyc-deals). One place_id lands
  in one neighborhood in every section.
- **No combined score.** A page is a stack of per-site sections, each in that site's own order
  with that site's own label; the other sites appear as "Elsewhere" badges (nyc-deals' owner
  decision of 2026-11-22). Cuisine ranks are numbered exactly as nyc-deals numbers its badges.
- **Static HTML**, built daily by `.github/workflows/build.yml`; works with JavaScript off.
- The hub publishes `docs/places.json` (place_id → its neighborhood page), in the shape family.js
  merges as an extra index, so every site can link a restaurant to its neighborhood.
- The build stops on an unreadable required source and refuses a >20% smaller place index
  without `--allow-shrink`.

## Consequences

The hub is only as fresh as the slowest site. Closed restaurants are left out and counted.
Rows the sites could not place (no coordinates, no NTA) are counted in the build report.
