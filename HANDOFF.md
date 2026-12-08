# Handoff

2026-12-08: first build. 197 neighborhood pages, 9,735 places in the index.

Next:
- When nyc-health-grades publishes `/nyc-health-grades/grades.json`, its badges and landing card
  appear on the next daily build with no code change.
- Happy hours (nyc-deals) and openings/closings (nyc-eats) are being added by those sites; when
  they publish, add a section for each here (hub/build.py, a `put(...)` loop like the Deals one).
- family.js in every site merges `docs/places.json` as the `hood` extra index ("More in <neighborhood>").
