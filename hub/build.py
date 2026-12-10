"""Regroup every family site's published lists by neighborhood.

The neighborhood is a 2020 Neighborhood Tabulation Area (NTA), the unit omakase and nyc-deals
already publish. It is taken from coordinates wherever there are any (ray casting in geo.py),
in this order: the place's Google coordinates on NYC Eats, then the award roster's, then the
row's own NTA code (omakase), then the row's own NTA name (nyc-deals). The same place_id
therefore lands in the same neighborhood in every section.

Each site keeps its own order and its own label. Rankings are shown side by side, never
combined into one score (the owner's rule, nyc-deals 2026-11-22), so a neighborhood page is
a stack of per-site sections, not one merged list.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from . import geo

ORIGIN = "https://kejjeh.github.io/"
HUB_URL = ORIGIN + "nyc-food/"
EATS_SHOWN = 15     # NYC Eats lists thousands; a page shows its best few and links to the rest
ROSTER_SHOWN = 25
PLACE_ID = re.compile(r"^[A-Za-z0-9_-]{10,300}$")   # the same test family.js applies


@dataclass
class Hood:
    code: str
    name: str
    borough: str
    slug: str = ""
    sections: dict = field(default_factory=dict)    # site key -> list of items
    totals: dict = field(default_factory=dict)      # site key -> how many before any cap
    eats_names: Counter = field(default_factory=Counter)

    def add(self, key: str, item: dict) -> None:
        self.sections.setdefault(key, []).append(item)


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _areas_by() -> tuple[dict, dict]:
    by_code, by_name = {}, {}
    for area, _, _ in geo._features():
        by_code.setdefault(area.code, area)
        by_name.setdefault(area.name, area)
    return by_code, by_name


def _site_url(sites: dict, key: str, place_id: str | None) -> str | None:
    """The site's own link for a place: its `#place=` URL, or its front page without one."""
    template = str((sites.get(key) or {}).get("url") or "")
    if not template.startswith(ORIGIN):
        return None
    if place_id:
        return template.replace("{place_id}", place_id)
    return template.split("#", 1)[0]


def merged_index(links: dict, extras: dict) -> tuple[dict, dict]:
    """links.json plus each extra index, merged the way family.js merges them."""
    sites = dict(links["sites"])
    places = {pid: dict(v) for pid, v in links["places"].items()}
    for key, data in extras.items():
        sites[key] = data["site"]
        for pid, v in data["places"].items():
            label = v.get("label") if isinstance(v, dict) else None
            if label:
                places.setdefault(pid, {})[key] = str(label)
    return sites, places


def build(inputs: dict) -> dict:
    links, eats, roster, deals = inputs["links"], inputs["eats"], inputs["roster"], inputs["deals"]
    sites, index = merged_index(links, inputs.get("extras", {}))
    by_code, by_name = _areas_by()

    # Where each place_id is, from the sources that carry coordinates.
    coords: dict[str, tuple[float, float]] = {}
    for r in eats["restaurants"]:
        if r.get("id") and r.get("lat") is not None and r.get("lng") is not None:
            coords.setdefault(r["id"], (r["lat"], r["lng"]))
    for v in roster["venues"]:
        if v.get("place_id") and v.get("lat") is not None and v.get("lng") is not None:
            coords.setdefault(v["place_id"], (v["lat"], v["lng"]))

    cache: dict[tuple, geo.Area | None] = {}

    def locate(lat, lng):
        k = (lat, lng)
        if k not in cache:
            cache[k] = geo.lookup(lat, lng)
        return cache[k]

    def area_for(pid=None, lat=None, lng=None, code=None, name=None):
        if pid and pid in coords:
            return locate(*coords[pid])
        if lat is not None and lng is not None:
            return locate(lat, lng)
        if code and code in by_code:
            return by_code[code]
        if name and name in by_name:
            return by_name[name]
        return None

    hoods: dict[str, Hood] = {}
    report: Counter = Counter()
    placed: dict[str, str] = {}    # place_id -> NTA code
    unkeyed: list[dict] = []       # placed rows with no place_id: searchable, but no restaurant page

    def put(key: str, area, item: dict) -> None:
        if area is None:
            report[f"{key}: no neighborhood"] += 1
            return
        h = hoods.get(area.code) or hoods.setdefault(area.code, Hood(area.code, area.name, area.borough))
        pid = item.get("place_id")
        if pid:
            placed.setdefault(pid, area.code)
        else:
            unkeyed.append({"name": item["name"], "key": key, "code": area.code, "url": item.get("url"),
                            "cuisine": item.get("cuisine")})
        item["badges"] = badges(pid, key)
        h.add(key, item)
        report[f"{key}: placed"] += 1

    def badges(pid: str | None, own: str) -> list[dict]:
        if not pid or pid not in index:
            return []
        out = []
        for key, label in index[pid].items():
            if key == own or key == "hood" or key not in sites:
                continue
            url = _site_url(sites, key, pid)
            if url:
                out.append({"key": key, "site": str(sites[key].get("name") or key), "label": str(label), "url": url})
        order = list(sites)
        return sorted(out, key=lambda b: order.index(b["key"]))

    def clean_pid(pid):
        return pid if isinstance(pid, str) and PLACE_ID.match(pid) else None

    # Deals: every one, in nyc-deals' own order.
    for d in deals["deals"]:
        pid = clean_pid(d.get("place_id"))
        price = d.get("deal_price")
        label = " · ".join(x for x in [str(d.get("meal") or "").capitalize() or None,
                                        f"${price:g}" if isinstance(price, (int, float)) else None] if x)
        put("deal", area_for(pid, name=d.get("neighborhood")),
            {"name": d.get("restaurant") or "?", "address": d.get("address"), "label": label or "Deal",
             "url": _site_url(sites, "deal", pid), "place_id": pid})

    # Happy hours: every one, in nyc-deals' own order (cheapest first).
    for hh in deals.get("happy_hours") or []:
        pid = clean_pid(hh.get("place_id"))
        cheapest = hh.get("cheapest")
        put("happy_hour", area_for(pid, hh.get("lat"), hh.get("lng"), name=hh.get("neighborhood")),
            {"name": hh.get("restaurant") or "?", "address": hh.get("address"),
             "label": f"from ${cheapest:g}" if isinstance(cheapest, (int, float)) else "Happy hour",
             "url": _site_url(sites, "happy_hour", pid), "place_id": pid})

    # Award roster: open or unverified venues, by the roster's own standing.
    for v in sorted(roster["venues"], key=lambda v: -(v.get("prestige") or 0)):
        if v.get("status") == "closed":
            report["roster: closed, left out"] += 1
            continue
        pid = clean_pid(v.get("place_id"))
        put("roster", area_for(pid, v.get("lat"), v.get("lng")),
            {"name": v.get("name") or "?", "address": v.get("address"),
             "label": v.get("top_honor_label") or "Award roster", "url": _site_url(sites, "roster", pid),
             "place_id": pid, "note": "unverified" if v.get("status") == "unverified" else None})

    # Each cuisine list: ranked by composite rating, numbered exactly as nyc-deals numbers its badges.
    for key, c in inputs["cuisines"].items():
        ranked = sorted((r for r in c["rows"] if r.get("composite_rating") is not None),
                        key=lambda r: r["composite_rating"], reverse=True)
        n = len(ranked)
        for i, r in enumerate(ranked, 1):
            if r.get("closed"):
                report[f"{key}: closed, left out"] += 1
                continue
            pid = clean_pid(r.get("place_id")) if r.get("google_trusted") else None
            put(key, area_for(pid, code=r.get("nta_code")),
                {"name": r.get("name") or "?", "address": r.get("address"), "label": f"#{i} of {n}",
                 "url": _site_url(sites, key, pid), "place_id": pid,
                 "note": "temporarily closed" if r.get("temporarily_closed") else None})

    # NYC Eats: by its own score; a page shows the best few.
    for r in sorted(eats["restaurants"], key=lambda r: -(r.get("score") or 0)):
        pid = clean_pid(r.get("id"))
        area = area_for(pid, r.get("lat"), r.get("lng"))
        score = r.get("score")
        grade = (r.get("grade") or {}).get("letter") if isinstance(r.get("grade"), dict) else None
        put("eats", area, {"name": r.get("name") or "?", "address": r.get("address"),
                           "label": f"score {score:.2f}" if isinstance(score, (int, float)) else "NYC Eats",
                           "url": _site_url(sites, "eats", pid), "place_id": pid,
                           "cuisine": r.get("cuisine"), "grade": grade})
        if area is not None and r.get("neighborhood"):
            hoods[area.code].eats_names[r["neighborhood"]] += 1

    # Caps, slugs, totals.
    used: set[str] = set()
    for h in sorted(hoods.values(), key=lambda h: h.code):
        slug = slugify(h.name) or h.code.lower()
        if slug in used:
            slug = f"{slug}-{h.code.lower()}"
        used.add(slug)
        h.slug = slug
        h.totals = {k: len(v) for k, v in h.sections.items()}
        if "eats" in h.sections:
            h.sections["eats"] = h.sections["eats"][:EATS_SHOWN]
        if "roster" in h.sections:
            h.sections["roster"] = h.sections["roster"][:ROSTER_SHOWN]

    by_code_hood = {h.code: h for h in hoods.values()}
    place_index = {pid: {"label": f"More in {by_code_hood[code].name}", "hood": by_code_hood[code].slug}
                   for pid, code in sorted(placed.items())}

    order = ["deal", "happy_hour", "roster", *inputs["cuisines"].keys(), "eats"]
    return {
        "hoods": sorted(hoods.values(), key=lambda h: (h.borough, h.name)),
        "order": order,
        "sites": sites,
        "places": place_index,
        "placed": placed,
        "unkeyed": unkeyed,
        "report": dict(sorted(report.items())),
        "as_of": {
            "NYC Eats": (eats.get("meta") or {}).get("generated_at"),
            "Award roster": roster.get("generated_at"),
            "NYC Deals": deals.get("generated_at"),
            "Place index": links.get("generated_at"),
        },
    }
