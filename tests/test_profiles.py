"""One restaurant page and one search across the family (ADR 0002): per-site blocks, never a merged score."""
from hub import build as hb
from hub import profiles as hp
from hub import render
from tests import fixtures as fx


def built(**over):
    i = fx.inputs(**over)
    r = hb.build(i)
    return i, r, *hp.build_profiles(i, r)


def test_a_place_page_gathers_every_site_as_its_own_block():
    _, _, profiles, _ = built()
    ay = profiles[fx.PID_A]
    assert ay["name"] == "Ay" and ay["hood"] == {"name": "West Village", "slug": "west-village"}
    assert ay["eats"]["score"] == 4.5 and ay["eats"]["url"].endswith("#place=" + fx.PID_A)
    assert ay["roster"]["honor"] == "One Michelin star"
    assert ay["rankings"] == [{"site": "Omakase list", "url": "https://kejjeh.github.io/omakase/omakase/#place=" + fx.PID_A,
                               "key": "omakase", "list": "Omakase list", "rank": 2, "of": 3, "composite": 4.5}]
    # No block holds a figure made by the hub: there is no combined score anywhere.
    assert not any(k in ay for k in ("score", "rating", "composite"))


def test_an_honor_is_listed_once_at_its_latest_year():
    _, _, profiles, _ = built()
    assert profiles[fx.PID_A]["roster"]["recognition"] == [{"source": "michelin", "level": "1 star", "year": 2025}]


def test_restaurant_week_says_in_or_out_of_the_season():
    _, _, profiles, _ = built()
    assert profiles[fx.PID_A]["rw"]["in"] is True and profiles[fx.PID_A]["rw"]["prices"] == ["$60"]
    assert profiles[fx.PID_A]["rw"]["ends"] == "2026-09-06"
    assert "rw" not in profiles[fx.PID_B]      # not on the roster: nothing claimed either way


def test_happy_hours_and_deals_keep_their_proof_and_reach_the_neighborhood_page():
    _, r, profiles, _ = built()
    hh = profiles[fx.PID_B]["happy_hours"][0]
    assert hh["cheapest"] == 5 and hh["proof_url"] == "https://bee.example/hh"
    assert profiles[fx.PID_C]["deals"][0]["price"] == 30
    gp = next(h for h in r["hoods"] if h.name == "Greenpoint")
    assert [i["label"] for i in gp.sections["happy_hour"]] == ["from $5"]


def test_an_untrusted_cuisine_match_never_lands_on_a_place_page():
    _, _, profiles, search = built()
    assert "rankings" not in profiles[fx.PID_B]      # "Untrusted" carries PID_B but google_trusted is false
    row = next(r for r in search["rows"] if r[0] == "Untrusted")
    assert row[1] is None and row[5] == "https://kejjeh.github.io/omakase/omakase/"


def test_a_health_grade_comes_from_the_grades_index_with_detail_when_published():
    extra = {"site": {"name": "NYC health grades", "url": "https://kejjeh.github.io/nyc-health-grades/#place={place_id}"},
             "places": {fx.PID_A: {"label": "Health grade A", "grade": "A"}}}
    health = {"places": [{"place_id": fx.PID_A, "grade": "A", "grade_date": "2026-05-19", "last_inspected": "2026-05-19"}]}
    _, _, profiles, search = built(extras={"grade": extra}, health=health)
    g = profiles[fx.PID_A]["grade"]
    assert g["label"] == "Health grade A" and g["grade_date"] == "2026-05-19"
    assert next(r for r in search["rows"] if r[1] == fx.PID_A)[4][0] == "Grade A"


def test_unsafe_links_are_dropped():
    i = fx.inputs()
    i["deals"]["happy_hours"][0]["proof_url"] = "javascript:alert(1)"
    i["eats"]["restaurants"][0]["website"] = "http://bee.example/"
    r = hb.build(i)
    profiles, _ = hp.build_profiles(i, r)
    assert "proof_url" not in profiles[fx.PID_B]["happy_hours"][0]
    assert "website" not in profiles[fx.PID_B]["eats"]


def test_search_rows_point_at_neighborhoods_and_the_more_listed_place_comes_first():
    _, _, _, search = built()
    names = [h[0] for h in search["hoods"]]
    ay = next(r for r in search["rows"] if r[1] == fx.PID_A)
    assert search["hoods"][ay[2]][0] == "West Village" and "West Village" in names
    assert search["rows"][0][1] == fx.PID_A      # on four sites: first among equal matches


def closed_case(roster="closed", ranked_closed=None, **eats):
    """The roster's status for PID_C, plus a cuisine list and NYC Eats when asked for."""
    i = fx.inputs()
    i["deals"]["deals"] = []
    i["roster"]["venues"].append({"name": "Cee", "place_id": fx.PID_C, "lat": fx.GP[0], "lng": fx.GP[1],
                                  "status": roster, "top_honor_label": "Bib Gourmand"})
    if ranked_closed is not None:
        i["cuisines"]["omakase"]["rows"].append({"name": "Cee", "composite_rating": 3.0, "google_trusted": True,
                                                 "place_id": fx.PID_C, "closed": ranked_closed})
    if eats:
        i["eats"]["restaurants"].append({"id": fx.PID_C, "name": "Cee", "lat": fx.GP[0], "lng": fx.GP[1], **eats})
    profiles, search = hp.build_profiles(i, hb.build(i))
    return profiles[fx.PID_C], next(r for r in search["rows"] if r[1] == fx.PID_C), search["rows"]


def test_a_closed_restaurant_says_so_in_search_and_on_its_page():
    """121 closed roster places, Shuko and ATLA among them, came up in search looking open (December 2026)."""
    profile, row, rows = closed_case()
    assert profile["closed"] is True and row[4][0] == "Closed"
    keyed = [r for r in rows if r[1]]
    assert keyed[-1] == row      # among equal matches, open places come first
    assert closed_case(roster="unknown", ranked_closed=True)[1][4][0] == "Closed"


def test_a_place_any_site_lists_as_open_is_not_marked_closed():
    for case in (closed_case(score=4.4), closed_case(ranked_closed=False), closed_case(roster="open", ranked_closed=True),
                 closed_case(roster="unknown")):
        assert "closed" not in case[0] and "Closed" not in case[1][4]
    # Its page still shows what the roster says.
    assert closed_case(score=4.4)[0]["roster"]["status"] == "closed"


def test_shards_are_stable_and_cover_every_place():
    assert hp.shard("ChIJV7QQ6kdZwokRax4615zpSGU") == hp.shard("ChIJV7QQ6kdZwokRax4615zpSGU")
    _, _, profiles, _ = built()
    s = hp.shards(profiles)
    assert len(s) == hp.SHARDS and sum(len(v) for v in s.values()) == len(profiles)
    assert fx.PID_A in s[hp.shard(fx.PID_A)]


def test_neighborhood_pages_link_each_name_to_its_restaurant_page():
    _, r, _, _ = built()
    wv = next(h for h in r["hoods"] if h.name == "West Village")
    page = render.hood_page(wv, r["order"], r["sites"], r["as_of"])
    assert f'href="../../p/?id={fx.PID_A}"' in page
    assert 'class="search"' in page and "search.js" in page


def test_the_place_page_shell_allows_only_its_own_scripts_and_osm_tiles():
    page = render.place_page({"NYC Eats": "2026-12-08"})
    assert "script-src 'self'" in page and "https://tile.openstreetmap.org" in page
    assert "place.js" in page and "<noscript>" in page
