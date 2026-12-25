"""Read what every family site has already published. Free: no Google call, no key.

Every input is a JSON file another site serves on GitHub Pages (kejjeh.github.io).
The hub never reads another repo's private data and never calls a billed API: it only
regroups what is already public, by neighborhood (ADR 0001).

`Fetcher` reads either the live sites (the default, used by the daily workflow) or local
checkouts laid out as <root>/<repo>/docs/... (`--local`, used offline and in tests).
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ORIGIN = "https://kejjeh.github.io"

# Required: the build stops rather than publish a hub with a site silently missing.
LINKS = "/nyc-deals/links.json"
EATS = "/nyc-eats/data/restaurants.json"
ROSTER = "/nyc-restaurants/data/venues.json"
DEALS = "/nyc-deals/data.json"
# Each cuisine list the place index names (links.json `sites`) is read from its own data.json.
CUISINE_URL = re.compile(r"^https://kejjeh\.github\.io/omakase/([a-z0-9-]+)/")

# Optional: an index shaped {site: {name, url}, places: {place_id: {label, ...}}} that family.js
# also merges (its EXTRA list). Missing today is fine; it adds badges once it is published.
EXTRAS = {"grade": "/nyc-health-grades/grades.json"}
# Optional detail for the restaurant pages: the health-grades site's own page data (grade date,
# last inspection, a closure). Missing is fine; the page then shows the badge label only.
HEALTH = "/nyc-health-grades/data/places.json"


class SourceError(RuntimeError):
    """A required published file could not be read or is not the shape the hub expects."""


@dataclass
class Fetcher:
    local_root: Path | None = None
    timeout: float = 60.0
    log: list[str] = field(default_factory=list)

    def _read(self, path: str) -> bytes:
        if self.local_root is not None:
            repo, _, rest = path.lstrip("/").partition("/")
            f = self.local_root / repo / "docs" / rest
            if not f.is_file():
                raise FileNotFoundError(str(f))
            return f.read_bytes()
        req = urllib.request.Request(ORIGIN + path, headers={"User-Agent": "nyc-food-hub"})
        with urllib.request.urlopen(req, timeout=self.timeout) as res:
            return res.read()

    def required(self, path: str):
        try:
            data = json.loads(self._read(path))
        except (OSError, urllib.error.URLError, ValueError) as e:
            raise SourceError(f"{path}: {e}") from e
        self.log.append(f"read {path}")
        return data

    def optional(self, path: str):
        try:
            data = json.loads(self._read(path))
        except (OSError, urllib.error.URLError, ValueError) as e:
            self.log.append(f"skipped {path} (not published: {type(e).__name__})")
            return None
        self.log.append(f"read {path}")
        return data


def _expect(cond: bool, what: str) -> None:
    if not cond:
        raise SourceError(what)


def unpack_columns(places) -> list[dict] | None:
    """The health-grades rows from either shape its places.json has had: a list of rows, or
    one column per field, `{field: [value per row]}`, where a column of few distinct values is
    `{"values": [...], "at": [index per row]}`. None when it is neither, or columns disagree in length."""
    if isinstance(places, list):
        return places
    if not isinstance(places, dict) or not places:
        return None
    columns = {}
    for name, col in places.items():
        if isinstance(col, dict):
            values, at = col.get("values"), col.get("at")
            if not (isinstance(values, list) and isinstance(at, list)
                    and all(isinstance(i, int) and 0 <= i < len(values) for i in at)):
                return None
            col = [values[i] for i in at]
        if not isinstance(col, list):
            return None
        columns[name] = col
    if len({len(c) for c in columns.values()}) != 1:
        return None
    return [dict(zip(columns, row)) for row in zip(*columns.values())]


def load_all(fetcher: Fetcher) -> dict:
    """Every input, checked for shape. Raises SourceError when a required one is wrong."""
    links = fetcher.required(LINKS)
    _expect(isinstance(links, dict) and isinstance(links.get("sites"), dict)
            and isinstance(links.get("places"), dict), f"{LINKS}: no sites/places")
    eats = fetcher.required(EATS)
    _expect(isinstance(eats, dict) and isinstance(eats.get("restaurants"), list), f"{EATS}: no restaurants")
    roster = fetcher.required(ROSTER)
    _expect(isinstance(roster, dict) and isinstance(roster.get("venues"), list), f"{ROSTER}: no venues")
    deals = fetcher.required(DEALS)
    _expect(isinstance(deals, dict) and isinstance(deals.get("deals"), list), f"{DEALS}: no deals")
    _expect(isinstance(deals.get("happy_hours", []), list), f"{DEALS}: happy_hours is not a list")

    cuisines = {}
    for key, site in links["sites"].items():
        m = CUISINE_URL.match(str(site.get("url", "")))
        if m:
            rows = fetcher.required(f"/omakase/{m.group(1)}/data.json")
            _expect(isinstance(rows, list), f"/omakase/{m.group(1)}/data.json: not a list")
            cuisines[key] = {"name": site.get("name") or key, "rows": rows}

    extras = {}
    for key, path in EXTRAS.items():
        data = fetcher.optional(path)
        if data is None:
            continue
        if isinstance(data, dict) and isinstance(data.get("site"), dict) and isinstance(data.get("places"), dict):
            extras[key] = data
        else:
            fetcher.log.append(f"skipped {path} (not the index shape)")
    health = fetcher.optional(HEALTH)
    if health is not None:
        rows = unpack_columns(health.get("places")) if isinstance(health, dict) else None
        if rows is None:
            fetcher.log.append(f"skipped {HEALTH} (not a shape the hub knows)")
        health = None if rows is None else {"places": rows}
    return {"links": links, "eats": eats, "roster": roster, "deals": deals,
            "cuisines": cuisines, "extras": extras, "health": health}
