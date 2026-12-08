"""The hub regroups what the sites publish; it must not re-score, merge rankings or misplace a place."""
from hub import build as hb
from hub.sources import EXTRAS
from tests import fixtures as fx


def hood(result, name):
    return next(h for h in result["hoods"] if h.name == name)


def test_each_place_lands_by_coordinates_and_the_same_place_lands_once():
    r = hb.build(fx.inputs())
    wv = hood(r, "West Village")
    assert [i["name"] for i in wv.sections["omakase"]] == ["Ay", "Untrusted"]
    assert r["places"][fx.PID_A] == {"label": "More in West Village", "hood": "west-village"}
    # A Deal with no coordinates anywhere falls back to its own published NTA name.
    assert r["places"][fx.PID_C]["hood"] == "greenpoint"


def test_rankings_keep_their_own_numbers_including_closed_rows():
    """nyc-deals numbers a cuisine list over every ranked row; the hub must show the same #i of n."""
    wv = hood(hb.build(fx.inputs()), "West Village")
    assert [i["label"] for i in wv.sections["omakase"]] == ["#2 of 3", "#3 of 3"]


def test_an_untrusted_google_match_carries_no_place_id():
    wv = hood(hb.build(fx.inputs()), "West Village")
    untrusted = wv.sections["omakase"][1]
    assert untrusted["place_id"] is None and untrusted["badges"] == []
    assert untrusted["url"] == "https://kejjeh.github.io/omakase/omakase/"


def test_closed_and_unplaceable_rows_are_counted_not_dropped_silently():
    rep = hb.build(fx.inputs())["report"]
    assert rep["roster: closed, left out"] == 1
    assert rep["roster: no neighborhood"] == 1
    assert rep["omakase: closed, left out"] == 1


def test_badges_are_the_other_sites_labels_side_by_side():
    wv = hood(hb.build(fx.inputs()), "West Village")
    ay = wv.sections["roster"][0]
    assert [b["key"] for b in ay["badges"]] == ["eats", "omakase"]     # never its own site, in index order
    assert ay["badges"][0]["url"] == "https://kejjeh.github.io/nyc-eats/#place=" + fx.PID_A


def test_an_extra_index_adds_a_badge_like_family_js():
    extra = {"site": {"name": "Health grades", "url": "https://kejjeh.github.io/nyc-health-grades/#place={place_id}"},
             "places": {fx.PID_A: {"label": "Health grade A"}}}
    assert "grade" in EXTRAS
    wv = hood(hb.build(fx.inputs(extras={"grade": extra})), "West Village")
    assert "Health grade A" in [b["label"] for b in wv.sections["roster"][0]["badges"]]


def test_an_off_origin_url_in_the_index_is_never_linked():
    i = fx.inputs()
    i["links"]["sites"]["eats"]["url"] = "https://evil.example/#place={place_id}"
    wv = hood(hb.build(i), "West Village")
    assert all(b["key"] != "eats" for b in wv.sections["roster"][0]["badges"])


def test_eats_is_capped_but_the_total_is_kept():
    many = [{"id": f"ChIJ{n:020d}", "name": f"R{n}", "lat": fx.WV[0], "lng": fx.WV[1], "score": 4 + n / 1000}
            for n in range(hb.EATS_SHOWN + 5)]
    i = fx.inputs()
    i["eats"]["restaurants"] = many
    wv = hood(hb.build(i), "West Village")
    assert len(wv.sections["eats"]) == hb.EATS_SHOWN
    assert wv.totals["eats"] == hb.EATS_SHOWN + 5
    assert wv.sections["eats"][0]["name"] == f"R{hb.EATS_SHOWN + 4}"     # NYC Eats' own order, best first
