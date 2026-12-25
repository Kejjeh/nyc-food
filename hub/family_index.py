"""docs/family.json: every badge the family's sites show, in one small file (ADR 0003).

Before it, each page of all six sites downloaded three indexes that repeat the same place_ids:
nyc-deals links.json, nyc-health-grades grades.json and this repo's places.json, 0.4 MB
compressed. `docs/family.js` `unpack` reads this one, and falls back to those three.

    {"sites": {key: {name, url}},            as links.json has them, then grade, then hood
     "ids":   "R-jsf0Fr...",                 8 characters per place, run together
     "labels": {key: {"values": [...], "at": [...]}}}   at: a number per place, 0 = no label,
                                                        else 1 + the label's place in values

A place is filed under the 8 characters before the last of its place_id: 48 random bits, where the
whole id is 27 characters that do not compress. Two places sharing them stops the build.
"""
from __future__ import annotations

import re
from collections import Counter

PACKED_ID = re.compile(r"^ChIJ[A-Za-z0-9_-]{23}$")   # the same test family.js applies


def short(place_id: str) -> str:
    return place_id[-9:-1]


def pack(sites: dict, places: dict[str, dict[str, str]]) -> tuple[dict, int]:
    """(the published file, how many places were left out for an unusual place_id)."""
    ids = [p for p in places if PACKED_ID.match(p)]
    seen: dict[str, str] = {}
    for p in ids:
        if seen.setdefault(short(p), p) != p:
            raise ValueError(f"place_ids {seen[short(p)]} and {p} share the key {short(p)}; family.json cannot hold both")
    # Neighbors together: long runs of one neighborhood label compress to almost nothing.
    ids.sort(key=lambda p: (places[p].get("hood", ""), p))
    labels = {}
    for key in sites:
        counts = Counter(places[p][key] for p in ids if key in places[p])
        values = sorted(counts, key=lambda v: (-counts[v], v))
        at = {v: i for i, v in enumerate(values, 1)}
        labels[key] = {"values": values, "at": [at.get(places[p].get(key), 0) for p in ids]}
    return {"sites": sites, "ids": "".join(map(short, ids)), "labels": labels}, len(places) - len(ids)
