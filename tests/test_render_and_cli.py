"""Pages escape everything other sites publish; the CLI refuses a broken source or a collapse."""
import json

import pytest

from hub import __main__ as cli
from hub import build as hb
from hub import render
from hub.sources import Fetcher, SourceError, load_all
from tests import fixtures as fx


def test_a_name_is_escaped_and_the_page_has_its_csp():
    i = fx.inputs()
    i["roster"]["venues"][0]["name"] = '<script>alert(1)</script>'
    r = hb.build(i)
    page = render.hood_page(next(h for h in r["hoods"] if h.name == "West Village"), r["order"], r["sites"], r["as_of"])
    assert "<script>alert" not in page and "&lt;script&gt;" in page
    assert "Content-Security-Policy" in page and "default-src 'none'" in page


def test_the_landing_page_lists_every_neighborhood_by_borough():
    r = hb.build(fx.inputs())
    page = render.landing(r, [{"name": "NYC Eats", "url": "https://kejjeh.github.io/nyc-eats/", "blurb": "x"},
                              {"name": "Bad", "url": "javascript:alert(1)", "blurb": "x"}])
    assert 'href="n/west-village/"' in page and 'href="n/greenpoint/"' in page
    assert "javascript:" not in page


def test_a_neighborhoods_happy_hours_are_not_counted_as_ranked():
    """The front page once added happy hours to "ranked": 4 ranked pizzerias and 6 happy hours read "10 ranked"."""
    i = fx.inputs()
    i["cuisines"]["omakase"]["rows"].append(
        {"name": "Gee", "composite_rating": 4.2, "google_trusted": False, "place_id": None, "nta_code": "BK0101"})
    hoods = {h.name: h for h in hb.build(i)["hoods"]}
    assert render._summary(hoods["Greenpoint"]) == "1 deal, 1 happy hour, 1 ranked, 1 on NYC Eats"
    assert render._summary(hoods["West Village"]) == "1 award, 2 ranked, 1 on NYC Eats"


def _tree(tmp_path, data):
    """Lay the fixture out as local checkouts: <root>/<repo>/docs/<path>."""
    files = {"nyc-deals/docs/links.json": data["links"], "nyc-eats/docs/data/restaurants.json": data["eats"],
             "nyc-restaurants/docs/data/venues.json": data["roster"], "nyc-deals/docs/data.json": data["deals"],
             "omakase/docs/omakase/data.json": data["cuisines"]["omakase"]["rows"]}
    for rel, obj in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj))
    return tmp_path


def test_sources_read_local_checkouts_and_skip_a_missing_optional_index(tmp_path):
    f = Fetcher(local_root=_tree(tmp_path, fx.inputs()))
    got = load_all(f)
    assert list(got["cuisines"]) == ["omakase"] and got["extras"] == {}
    assert any("skipped /nyc-health-grades/grades.json" in line for line in f.log)


ROWS = [{"place_id": fx.PID_A, "grade": "A", "closed_on": None}, {"place_id": fx.PID_B, "grade": None, "closed_on": "2026-12-01"}]
COLUMNS = {"place_id": [fx.PID_A, fx.PID_B], "grade": {"values": ["A", None], "at": [0, 1]}, "closed_on": [None, "2026-12-01"]}


@pytest.mark.parametrize("places, want", [
    (ROWS, ROWS),
    (COLUMNS, ROWS),
    ({**COLUMNS, "grade": ["A"]}, None),                          # a short column would shift every grade after it
    ({**COLUMNS, "grade": {"values": ["A"], "at": [0, 1]}}, None),
    ({}, None), ("rows", None), (None, None),
])
def test_health_rows_are_read_as_rows_or_as_columns_and_a_broken_file_is_skipped(tmp_path, places, want):
    """nyc-health-grades packs its page data by column to halve the download; the hub reads the same file."""
    root = _tree(tmp_path, fx.inputs())
    p = root / "nyc-health-grades/docs/data/places.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"meta": {}, "places": places}))
    f = Fetcher(local_root=root)
    assert load_all(f)["health"] == (None if want is None else {"places": want})
    assert any("skipped /nyc-health-grades/data/places.json" in line for line in f.log) == (want is None)


def test_a_missing_required_source_stops_the_build(tmp_path):
    root = _tree(tmp_path, fx.inputs())
    (root / "nyc-eats/docs/data/restaurants.json").unlink()
    with pytest.raises(SourceError):
        load_all(Fetcher(local_root=root))


def test_the_cli_writes_pages_then_refuses_a_shrink(tmp_path, monkeypatch, capsys):
    root = _tree(tmp_path / "src", fx.inputs())
    out = tmp_path / "out"
    (out / "docs").mkdir(parents=True)
    (out / "config").mkdir()
    (out / "config/sites.json").write_text(json.dumps({"sites": []}))
    monkeypatch.setattr(cli, "ROOT", out)
    monkeypatch.setattr(cli, "DOCS", out / "docs")
    assert cli.main(["build", "--local", str(root)]) == 0
    assert (out / "docs/n/west-village/index.html").is_file()
    assert (out / "docs/p/index.html").is_file() and (out / "docs/search.json").is_file()
    from hub import profiles as hp
    shard = json.loads((out / f"docs/p/d/{hp.shard(fx.PID_A)}.json").read_text())
    assert shard[fx.PID_A]["name"] == "Ay" and len(list((out / "docs/p/d").iterdir())) == hp.SHARDS
    assert "files changed: 0" in (cli.main(["build", "--local", str(root)]) == 0 and capsys.readouterr().out)

    # The place index collapses (a source published nearly nothing): refuse, unless told it is real.
    data = fx.inputs()
    data["eats"]["restaurants"], data["roster"]["venues"], data["deals"]["deals"] = [], [], []
    _tree(tmp_path / "src", data)
    assert cli.main(["build", "--local", str(root)]) == 3
    assert cli.main(["build", "--local", str(root), "--allow-shrink"]) == 0
