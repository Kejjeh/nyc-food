"""Static HTML for the front page and one page per neighborhood.

Every value from another site goes through `esc()`, and every link through `safe_url()`
(https on the family's origin, or a restaurant's own https page for a Deal's Proof). The pages
work with JavaScript off; hub.js only adds the neighborhood filter and `#place=` jumps.
"""
from __future__ import annotations

import html
from collections import defaultdict
from urllib.parse import quote

from .build import ORIGIN

ASSET_V = "7"   # bump on any change to hub.css / hub.js / search.js / place.js / family.js
BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
TITLES = {"deal": "Set-menu deals", "happy_hour": "Happy hours", "roster": "Award winners", "eats": "Best rated on NYC Eats"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
       "img-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'")
# The restaurant page also draws a map: Leaflet (vendored, as on nyc-deals) over OpenStreetMap's own tiles.
CSP_PLACE = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
             "img-src 'self' data: https://tile.openstreetmap.org; manifest-src 'self'; base-uri 'none'; "
             "form-action 'none'")


def esc(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def safe_url(u) -> str | None:
    u = str(u or "")
    return u if u.startswith(ORIGIN) else None


def _head(title: str, root: str, description: str, csp: str = CSP, extra: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{root}hub.css?v={ASSET_V}">{extra}
</head>
"""


def _family_footer(root: str, as_of: dict) -> str:
    stamps = " · ".join(f"{esc(k)} {esc(str(v)[:10])}" for k, v in as_of.items() if v)
    return f"""<footer class="foot">
  <p>Regrouped by neighborhood from what each site of the family already publishes; nothing here is
     scored again. Each site keeps its own order and label, shown side by side and never combined.
     Neighborhoods are the city's 2020 Neighborhood Tabulation Areas, found from each place's coordinates.</p>
  <p class="asof">Data as of: {stamps}</p>
  <p>Personal, non-commercial tool. <a href="{root}">All neighborhoods</a></p>
</footer>
"""


def search_box(root: str, big: bool = False) -> str:
    """One search box across every site: shown by search.js (hidden with JavaScript off)."""
    return (f'<div class="search{" big" if big else ""}" role="search" data-root="{esc(root)}" hidden>'
            f'<label class="sr" for="q">Search every restaurant and neighborhood</label>'
            f'<input id="q" type="search" placeholder="Search any restaurant, cuisine or neighborhood" '
            f'autocomplete="off" spellcheck="false" aria-controls="qres">'
            f'<div id="qres" class="qres" role="region" aria-live="polite" hidden></div></div>')


def profile_url(root: str, pid: str) -> str:
    return f"{root}p/?id={quote(pid, safe='')}"


def _link(text: str, url) -> str:
    u = safe_url(url)
    return f'<a href="{esc(u)}">{esc(text)}</a>' if u else esc(text)


def _item(it: dict, root: str = "../../") -> str:
    bits = [f'<span class="label">{_link(it["label"], it.get("url"))}</span>']
    if it.get("note"):
        bits.append(f'<span class="note">{esc(it["note"])}</span>')
    if it.get("grade"):
        bits.append(f'<span class="grade" title="City health grade">{esc(it["grade"])}</span>')
    badges = ""
    if it.get("badges"):
        parts = [f'<a href="{esc(b["url"])}" title="{esc(b["site"])}">{esc(b["label"])}</a>'
                 for b in it["badges"] if safe_url(b.get("url"))]
        if parts:
            badges = f'<p class="family">Elsewhere: {" · ".join(parts)}</p>'
    meta = " · ".join(esc(x) for x in [it.get("cuisine"), it.get("address")] if x)
    pid = f' data-place="{esc(it["place_id"])}"' if it.get("place_id") else ""
    name = (f'<a href="{esc(profile_url(root, it["place_id"]))}">{esc(it["name"])}</a>' if it.get("place_id")
            else _link(it["name"], it.get("url")))
    return (f'<li{pid}><div class="row"><span class="name">{name}</span>'
            f'{"".join(bits)}</div>{f"<p class=meta>{meta}</p>" if meta else ""}{badges}</li>')


def hood_page(h, order: list[str], sites: dict, as_of: dict) -> str:
    root = "../../"
    sections = []
    for key in order:
        items = h.sections.get(key)
        if not items:
            continue
        site = sites.get(key) or {}
        title = TITLES.get(key) or str(site.get("name") or key)
        home = safe_url(str(site.get("url") or "").split("#", 1)[0])
        total = h.totals.get(key, len(items))
        more = ""
        if total > len(items):
            if key == "eats" and h.eats_names:
                names = "~".join(n for n, _ in h.eats_names.most_common())
                more_url = f"{home}#scope=all&neighborhood={quote(names, safe='~')}"
            else:
                more_url = home
            more = (f'<p class="more">Showing {len(items)} of {total}. '
                    f'{_link("See the rest on " + str(site.get("name") or key), more_url)}</p>')
        head = _link(title, home)
        sections.append(f'<section class="site" id="{esc(key)}"><h2>{head} <span class="count">{total}</span></h2>'
                        f'<ol>{"".join(_item(it) for it in items)}</ol>{more}</section>')
    jump = " · ".join(f'<a href="#{esc(k)}">{esc(TITLES.get(k) or (sites.get(k) or {}).get("name") or k)}</a>'
                      for k in order if h.sections.get(k))
    desc = f"Where to eat in {h.name}, {h.borough}: every list from the NYC food family in one place."
    return (_head(f"{h.name}, {h.borough} · NYC Food", root, desc) +
            f"""<body>
<header class="top"><div class="wrap">
  <p class="crumb"><a href="{root}">NYC Food</a> › {esc(h.borough)}</p>
  {search_box(root)}
  <h1>{esc(h.name)}</h1>
  <p class="jump">{jump}</p>
</div></header>
<main class="wrap">
{"".join(sections)}
</main>
<div class="wrap">{_family_footer(root, as_of)}</div>
<script src="{root}family.js?v={ASSET_V}"></script>
<script src="{root}search.js?v={ASSET_V}"></script>
<script src="{root}hub.js?v={ASSET_V}"></script>
</body>
</html>
""")


def _summary(h) -> str:
    parts = []
    t = h.totals
    if t.get("deal"):
        parts.append(f'{t["deal"]} deal{"s" if t["deal"] != 1 else ""}')
    if t.get("happy_hour"):
        parts.append(f'{t["happy_hour"]} happy hour{"s" if t["happy_hour"] != 1 else ""}')
    if t.get("roster"):
        parts.append(f'{t["roster"]} award{"s" if t["roster"] != 1 else ""}')
    ranked = sum(v for k, v in t.items() if k not in ("deal", "happy_hour", "roster", "eats"))
    if ranked:
        parts.append(f"{ranked} ranked")
    if t.get("eats"):
        parts.append(f'{t["eats"]} on NYC Eats')
    return ", ".join(parts)


def landing(result: dict, site_cards: list[dict]) -> str:
    root = ""
    by_boro = defaultdict(list)
    for h in result["hoods"]:
        by_boro[h.borough].append(h)
    cols = []
    for b in [b for b in BOROUGHS if b in by_boro] + sorted(set(by_boro) - set(BOROUGHS)):
        lis = "".join(
            f'<li data-name="{esc(h.name.lower())}"><a href="n/{esc(h.slug)}/">{esc(h.name)}</a>'
            f' <span class="sum">{esc(_summary(h))}</span></li>'
            for h in sorted(by_boro[b], key=lambda h: h.name))
        cols.append(f'<section class="boro"><h3>{esc(b)} <span class="count">{len(by_boro[b])}</span></h3><ul>{lis}</ul></section>')
    cards = "".join(
        f'<li class="card"><a href="{esc(c["url"])}"><strong>{esc(c["name"])}</strong></a><p>{esc(c["blurb"])}</p></li>'
        for c in site_cards if safe_url(c.get("url")))
    n_places = len(result["places"])
    desc = "Every NYC food list the family keeps, by neighborhood: awards, rankings, deals and the wider guide."
    return (_head("NYC Food · by neighborhood", root, desc) +
            f"""<body>
<header class="top hero"><div class="wrap">
  <h1>NYC Food</h1>
  <p class="lede">Look up any restaurant to see everything these sites know about it on one page: its
     Google stars, health grade, happy hour and deals, cuisine rankings, awards and Restaurant Week.
     Or pick a neighborhood to see them all side by side.</p>
  {search_box(root, big=True)}
</div></header>
<main class="wrap">
  <section aria-labelledby="sites-h">
    <h2 id="sites-h">The sites</h2>
    <ul class="cards">{cards}</ul>
  </section>
  <section aria-labelledby="hoods-h">
    <h2 id="hoods-h">Neighborhoods <span class="count">{len(result["hoods"])}</span></h2>
    <p class="hint">{n_places:,} restaurants placed. <label for="hoodq" class="sr">Find a neighborhood</label>
       <input id="hoodq" type="search" placeholder="Find a neighborhood" autocomplete="off" hidden></p>
    <p id="noHood" class="hint" hidden>No neighborhood by that name.</p>
    <div class="boros">{"".join(cols)}</div>
  </section>
</main>
<div class="wrap">{_family_footer(root, result["as_of"])}</div>
<script src="family.js?v={ASSET_V}"></script>
<script src="search.js?v={ASSET_V}"></script>
<script src="hub.js?v={ASSET_V}"></script>
</body>
</html>
""")


def place_page(as_of: dict) -> str:
    """The one restaurant page, docs/p/index.html: a shell that place.js fills from ?id=<place_id>."""
    root = "../"
    extra = f'\n<link rel="stylesheet" href="{root}vendor/leaflet-1.9.4/leaflet.css">'
    desc = "One restaurant, everything the NYC food sites know about it: stars, health grade, deals, rankings, awards."
    return (_head("Restaurant · NYC Food", root, desc, CSP_PLACE, extra) +
            f"""<body>
<header class="top"><div class="wrap">
  <p class="crumb"><a href="{root}">NYC Food</a> › <span id="crumb">Restaurant</span></p>
  {search_box(root)}
  <h1 id="pname">Restaurant</h1>
  <p id="psub" class="lede"></p>
</div></header>
<main class="wrap" id="place">
  <noscript><p>This page is drawn by JavaScript. Without it, <a href="{root}">browse by neighborhood</a>.</p></noscript>
  <p id="pmsg" class="hint">Loading…</p>
</main>
<div class="wrap"><footer class="foot">
  <p>Each block is one site's own figures, with a link back to it. Nothing is combined into a new score.
     Stars are Google's, as NYC Eats and the award roster show them; health grades are the city's.</p>
  <p class="asof">Data as of: {" · ".join(f"{esc(k)} {esc(str(v)[:10])}" for k, v in as_of.items() if v)}</p>
  <p>Personal, non-commercial tool. <a href="{root}">All neighborhoods</a></p>
</footer></div>
<script src="{root}family.js?v={ASSET_V}"></script>
<script src="{root}search.js?v={ASSET_V}"></script>
<script src="{root}place.js?v={ASSET_V}"></script>
</body>
</html>
""")
