"""One page per restaurant, and one search box across every site (ADR 0002).

Everything is keyed by the Google place_id the sites already publish. A restaurant page is a
stack of per-site blocks, each carrying that site's own figures and a link back to it: NYC Eats'
Google stars and score, the health grade, happy hours and set-menu deals, each cuisine list's
own rank, the award roster's honors and the Restaurant Week season. Nothing is combined into a
new score (nyc-deals' owner rule of 2026-11-22) and nothing calls Google (ADR 0001).

The pages are rendered in the browser from small JSON shards (`docs/p/d/<xx>.json`), because ten
thousand static pages would be rebuilt and recommitted every day for a changed score. The shard of
a place_id is FNV-1a 32-bit of its key's ASCII bytes, mod SHARDS, as two hex digits; `docs/place.js`
computes the same number. The key is the 8 characters before a place_id's last (family_index.short),
so that a search result can name a restaurant page in 8 characters.

The search index (`docs/search.json`) has one row per restaurant: the place_ids above, plus the
rows a site lists with no place_id (an untrusted Google match, a roster venue sharing one), which
link to their own site instead of a restaurant page. `pack_search` writes it by column.
"""
from __future__ import annotations

from collections import Counter

from . import family_index
from .build import ORIGIN, PLACE_ID, _site_url

SHARDS = 256
HUB_PATH = "/nyc-food/"


def shard(pid: str) -> str:
    h = 0x811C9DC5
    for b in family_index.short(pid).encode("ascii", "replace"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h % SHARDS:02x}"


def _pid(v):
    return v if isinstance(v, str) and PLACE_ID.match(v) else None


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _https(u):
    """A restaurant's own page or a Google Maps link: shown only if it is https."""
    u = str(u or "")
    return u if u.startswith("https://") and len(u) < 2000 else None


def _family(u):
    u = str(u or "")
    return u if u.startswith(ORIGIN) else None


def _drop_empty(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [], {})}


def _is_closed(blocks: dict) -> bool:
    """Some site marks the restaurant closed and no site lists it as open.

    NYC Eats leaves closed places out, so a place it lists is open there; a happy hour or a deal is
    checked on the restaurant's own page. When the sites disagree the place is not marked: its page
    shows what each one says."""
    ranked = [bool(r.get("closed")) for r in blocks.get("rankings", [])]
    roster = (blocks.get("roster") or {}).get("status")
    if "eats" in blocks or "deals" in blocks or "happy_hours" in blocks or roster == "open" or False in ranked:
        return False
    return roster == "closed" or True in ranked


class _Place:
    __slots__ = ("pid", "names", "address", "borough", "lat", "lng", "blocks", "tags", "cuisine")

    def __init__(self, pid):
        self.pid = pid
        self.names: list[str] = []
        self.address = self.borough = self.lat = self.lng = self.cuisine = None
        self.blocks: dict = {}
        self.tags: list[str] = []

    def see(self, name=None, address=None, borough=None, lat=None, lng=None, cuisine=None):
        if name and name not in self.names:
            self.names.append(str(name))
        self.address = self.address or address
        self.borough = self.borough or borough
        self.cuisine = self.cuisine or cuisine
        if self.lat is None and _num(lat) is not None and _num(lng) is not None:
            self.lat, self.lng = round(lat, 5), round(lng, 5)


def build_profiles(inputs: dict, result: dict) -> tuple[dict, dict]:
    """(profiles by place_id, the search index). `result` is hub.build.build()'s output."""
    sites = result["sites"]
    hood_of = {}
    for h in result["hoods"]:
        hood_of[h.code] = h
    places: dict[str, _Place] = {}

    def place(pid) -> _Place:
        return places.get(pid) or places.setdefault(pid, _Place(pid))

    def site(key, pid):
        s = sites.get(key) or {}
        return {"site": str(s.get("name") or key), "url": _family(_site_url(sites, key, pid))}

    # NYC Eats: Google's stars and review count, NYC Eats' own score, and the facts it keeps.
    for r in inputs["eats"]["restaurants"]:
        pid = _pid(r.get("id"))
        if not pid:
            continue
        p = place(pid)
        p.see(r.get("name"), r.get("address"), r.get("borough"), r.get("lat"), r.get("lng"), r.get("cuisine"))
        grade = r.get("grade") if isinstance(r.get("grade"), dict) else {}
        p.blocks["eats"] = _drop_empty({
            **site("eats", pid), "rating": _num(r.get("rating")), "reviews": _num(r.get("reviews")),
            "score": _num(r.get("score")), "price": _num(r.get("price")), "cuisine": r.get("cuisine"),
            "categories": [str(c) for c in r.get("categories") or []], "awards": [str(a) for a in r.get("awards") or []],
            "opened": r.get("opened"), "phone": r.get("phone"), "website": _https(r.get("website")),
            "maps_url": _https(r.get("maps_url")), "hours": [str(x) for x in r.get("hours_text") or []][:7],
            "grade": grade.get("letter"), "grade_date": grade.get("date"),
            "restaurant_week": r.get("restaurant_week") is True or None,
        })
        if _num(r.get("rating")) is not None:
            p.tags.append(f"{r['rating']:.1f}★")

    # Award roster: its honors and the Restaurant Week season it carries.
    roster = inputs["roster"]
    season, season_end = roster.get("season_label"), roster.get("program_end")
    for v in roster["venues"]:
        pid = _pid(v.get("place_id"))
        if not pid:
            continue
        p = place(pid)
        p.see(v.get("name"), v.get("address"), v.get("borough"), v.get("lat"), v.get("lng"))
        rec, seen_rec = [], set()
        for x in sorted((x for x in v.get("recognition") or [] if isinstance(x, dict)),
                        key=lambda x: -(x.get("year") or 0)):
            k = (x.get("source"), x.get("level"), x.get("award"))
            if k not in seen_rec:     # the latest year of each honor; the roster keeps the full history
                seen_rec.add(k)
                rec.append(x)
        p.blocks["roster"] = _drop_empty({
            **site("roster", pid), "honor": v.get("top_honor_label"), "honor_year": v.get("top_honor_year"),
            "award_count": _num(v.get("award_count")), "first_year": v.get("first_award_year"),
            "last_year": v.get("last_award_year"), "status": v.get("status"),
            "rating": _num(v.get("rating")), "reviews": _num(v.get("ratings_total")),
            "recognition": [_drop_empty({"source": x.get("source"), "level": x.get("level"), "award": x.get("award"),
                                         "year": x.get("year"), "rank": x.get("rank"), "url": _https(x.get("url"))})
                            for x in rec[:8]],
        })
        if v.get("top_honor_label") and v.get("status") != "closed":
            p.tags.append(str(v["top_honor_label"]))
        rw = v.get("rw")
        if season:
            p.blocks["rw"] = _drop_empty({
                "site": "Restaurant Week", "url": ORIGIN + "nyc-restaurants/restaurant-week.html",
                "season": season, "ends": season_end, "in": bool(rw),
                "prices": [str(x) for x in (rw or {}).get("price_tiers") or []],
                "meals": [str(x) for x in (rw or {}).get("meal_periods") or []],
                "reserve": _https((rw or {}).get("reserve")),
            })
            if rw:
                p.tags.append(f"Restaurant Week {season}")

    # Each cuisine list: rank i of n exactly as the hub and nyc-deals number it.
    for key, c in inputs["cuisines"].items():
        ranked = sorted((r for r in c["rows"] if r.get("composite_rating") is not None),
                        key=lambda r: r["composite_rating"], reverse=True)
        n = len(ranked)
        for i, r in enumerate(ranked, 1):
            pid = _pid(r.get("place_id")) if r.get("google_trusted") else None
            if not pid:
                continue
            p = place(pid)
            p.see(r.get("name"), r.get("address"), r.get("borough"), r.get("lat"), r.get("lng"), r.get("subtype"))
            p.blocks.setdefault("rankings", []).append(_drop_empty({
                **site(key, pid), "key": key, "list": c["name"], "rank": i, "of": n,
                "composite": _num(r.get("composite_rating")), "sources": r.get("sources"),
                "value_percentile": _num(r.get("value_percentile")), "price": r.get("price_level"),
                "closed": True if r.get("closed") else None,
                "temporarily_closed": True if r.get("temporarily_closed") else None,
            }))
            if not r.get("closed"):
                p.tags.append(f"{c['name'].removesuffix(' list')} #{i}")

    # NYC Deals: set-menu deals and happy hours, with each one's proof on the restaurant's own page.
    deals = inputs["deals"]
    for d in deals["deals"]:
        pid = _pid(d.get("place_id"))
        if not pid:
            continue
        p = place(pid)
        p.see(d.get("restaurant"), d.get("address"), d.get("borough"), d.get("lat"), d.get("lng"))
        p.blocks.setdefault("deals", []).append(_drop_empty({
            **site("deal", pid), "meal": d.get("meal"), "days": d.get("days"), "price": _num(d.get("deal_price")),
            "courses": _num(d.get("courses")), "proof_url": _https(d.get("proof_url")),
            "checked_on": d.get("checked_on"), "notes": d.get("notes"),
        }))
        if _num(d.get("deal_price")) is not None:
            p.tags.append(f"Deal ${d['deal_price']:g}")
    for h in deals.get("happy_hours") or []:
        pid = _pid(h.get("place_id"))
        if not pid:
            continue
        p = place(pid)
        p.see(h.get("restaurant"), h.get("address"), h.get("borough"), h.get("lat"), h.get("lng"))
        p.blocks.setdefault("happy_hours", []).append(_drop_empty({
            **site("happy_hour", pid), "days": h.get("days"), "start": h.get("start"), "end": h.get("end"),
            "where": h.get("where"), "cheapest": _num(h.get("cheapest")),
            "offers": [_drop_empty({"item": o.get("item"), "price": _num(o.get("price")), "kind": o.get("kind")})
                       for o in h.get("offers") or [] if isinstance(o, dict)][:12],
            "proof_url": _https(h.get("proof_url")), "checked_on": h.get("checked_on"), "notes": h.get("notes"),
        }))
        if _num(h.get("cheapest")) is not None:
            p.tags.append(f"Happy hour from ${h['cheapest']:g}")

    # Health grade: the badge every site shows, plus the health-grades site's own detail when published.
    grade_index = (inputs.get("extras", {}).get("grade") or {}).get("places") or {}
    health = {}
    for row in (inputs.get("health") or {}).get("places") or []:
        if isinstance(row, dict) and _pid(row.get("place_id")):
            health[row["place_id"]] = row
    for pid in places:
        g, row = grade_index.get(pid), health.get(pid)
        if not g and not row:
            continue
        g = g if isinstance(g, dict) else {}
        row = row or {}
        places[pid].blocks["grade"] = _drop_empty({
            **site("grade", pid), "label": g.get("label"), "grade": g.get("grade") or row.get("grade"),
            "grade_date": row.get("grade_date"), "last_inspected": row.get("last_inspected"),
            "closed_on": row.get("closed_on"), "pending": True if row.get("pending") else None,
            "dohmh_name": row.get("name"),
        })
        letter = g.get("grade") or row.get("grade")
        if letter in ("A", "B", "C"):
            places[pid].tags.insert(0, f"Grade {letter}")

    # Where: the neighborhood page the hub put it on.
    placed = result.get("placed", {})
    profiles = {}
    for pid, p in sorted(places.items()):
        h = hood_of.get(placed.get(pid))
        profiles[pid] = _drop_empty({
            "name": p.names[0] if p.names else "?", "also": p.names[1:4], "address": p.address,
            "borough": (h.borough if h else None) or p.borough, "cuisine": p.cuisine,
            "hood": {"name": h.name, "slug": h.slug} if h else None,
            "lat": p.lat, "lng": p.lng, "closed": True if _is_closed(p.blocks) else None, **p.blocks,
        })

    # The search index: compact rows, neighborhoods by position.
    hoods = sorted(result["hoods"], key=lambda h: (h.borough, h.name))
    hood_pos = {h.code: i for i, h in enumerate(hoods)}
    rows = []
    def notability(kv):
        # Search ties go to open places, then to the place more of the family lists, then NYC Eats' own
        # order, then A-Z.
        p = kv[1]
        n = sum(len(v) if isinstance(v, list) else 1 for k, v in p.blocks.items() if k != "rw")
        return (_is_closed(p.blocks), -n, -((p.blocks.get("eats") or {}).get("score") or 0), (p.names[0] if p.names else "").lower())

    for pid, p in sorted(places.items(), key=notability):
        code = placed.get(pid)
        rows.append([p.names[0] if p.names else "?", pid, hood_pos.get(code, -1), p.cuisine or "",
                     (["Closed"] if _is_closed(p.blocks) else []) + list(dict.fromkeys(p.tags))[:6]])
    seen = set()
    for u in result.get("unkeyed", []):
        k = (u["name"].lower(), u["code"], u["key"])
        if k in seen or u["key"] == "eats":
            continue
        seen.add(k)
        s = sites.get(u["key"]) or {}
        rows.append([u["name"], None, hood_pos.get(u["code"], -1), u.get("cuisine") or "",
                     [str(s.get("name") or u["key"])], _family(u.get("url"))])
    search = {
        "_doc": "One column per field, one entry per restaurant on any family site; docs/search.js unpacks it. "
                "Built by `python -m hub build` (hub/profiles.py pack_search); do not hand-edit.",
        "as_of": result["as_of"],
        "hoods": [[h.name, h.borough, h.slug] for h in hoods],
        "rows": rows,
    }
    return profiles, search


def shards(profiles: dict) -> dict[str, dict]:
    out = {f"{i:02x}": {} for i in range(SHARDS)}
    for pid, prof in profiles.items():
        out[shard(pid)][pid] = prof
    return out


def pack_search(search: dict) -> dict:
    """The published search index: `rows` turned into columns, each repeated text written once.

    `rows` is [name, place_id|null, neighborhood index|-1, cuisine, tags, (url)]. Published:
    `names`; `ids`, 8 characters per row (spaces for a row with no place_id, whose address is in
    `urls` by row number); `hood`; and `cuisine` and `tags` as numbers into `cuisines` and `tag_names`.
    Whole place_ids were half of the download and do not compress.
    """
    rows = search["rows"]
    keys = [family_index.short(r[1]) if r[1] else " " * 8 for r in rows]
    shared = [k for k, n in Counter(keys).items() if n > 1 and k.strip()]
    if shared or any(len(k) != 8 for k in keys):
        raise ValueError(f"place_ids that cannot be told apart by their key: {shared[:3]}")
    cuisines = [c for c, _ in Counter(r[3] for r in rows).most_common()]
    tags = [t for t, _ in Counter(t for r in rows for t in r[4]).most_common()]
    at_c, at_t = {c: i for i, c in enumerate(cuisines)}, {t: i for i, t in enumerate(tags)}
    return {**{k: v for k, v in search.items() if k != "rows"},
            "cuisines": cuisines, "tag_names": tags,
            "names": [r[0] for r in rows], "ids": "".join(keys), "hood": [r[2] for r in rows],
            "cuisine": [at_c[r[3]] for r in rows], "tags": [[at_t[t] for t in r[4]] for r in rows],
            "urls": {str(i): r[5] for i, r in enumerate(rows) if len(r) > 5 and r[5]}}
