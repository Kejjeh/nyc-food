# 0003. One packed file with every badge

Date: 2026-12-25. Status: accepted (owner's speed target: small sites under 0.3 MB to open).

## Context

Every page of all six sites loaded three indexes through `family.js`: nyc-deals `links.json` (43 KB compressed),
nyc-health-grades `grades.json` (129 KB) and this repo's `places.json` (223 KB). Most of that is place_ids,
which do not compress, repeated in each file.

## Decision

- The daily build, which already reads the other two, joins the three into `docs/family.json` (`hub/family_index.py`): 81 KB.
- A place is filed under 8 characters of its place_id. Two places sharing them stops the build; the 9,903 of today don't.
- `family.js` (all six copies) reads that file first. When it can't, it reads the three indexes as before;
  when one index is missing from the packed file, it reads just that one. So neither side has to ship first.
- The three indexes stay published: the hub's own build and other readers use them.

## Consequences

- A new Deal, rank or grade shows as a badge on the other sites after the hub's next daily build (13:30 UTC),
  up to a day later than before. Each site's own data is not affected.
