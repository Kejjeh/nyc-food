"""docs/family.json, written by the hub and read by family.js on all six sites (ADR 0003).

A slip between the two would put one restaurant's grade or award on another, on every site at once,
so these run the real reader over what the real writer wrote.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hub import family_index

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
O = "https://kejjeh.github.io/"
SITES = {k: {"name": k.title(), "url": f"{O}{k}/#place={{place_id}}"} for k in ("eats", "roster", "grade", "hood")}
A, B, C = ("ChIJ--0tR8FZwokR_41VccbZu3k", "ChIJ--ORRABZwokRjpPKbOlCC1k", "ChIJV7QQ6kdZwokRax4615zpSGU")
PLACES = {A: {"eats": "NYC Eats score 4.50", "hood": "More in Soho"}, B: {"grade": "Health grade A", "hood": "More in Astoria"},
          C: {"roster": "Three Michelin stars", "grade": "Health grade A", "hood": "More in Soho"}}


def badges(files: dict, pids: list) -> list:
    """What family.js shows for each place when the site serves `files`, and which files it asked for."""
    js = (f"const F=require({json.dumps(str(ROOT / 'docs' / 'family.js'))});const R={json.dumps(files)};const asked=[];"
          "F.loadLinks(async(u)=>{asked.push(u);return{ok:u in R,json:async()=>R[u]}}).then(L=>console.log(JSON.stringify("
          f"[{json.dumps(pids)}.map(p=>F.badgesFor(L,p,[]).map(b=>[b.key,b.label,b.url])),asked])))")
    return json.loads(subprocess.run([NODE, "-e", js], capture_output=True, text=True, check=True, timeout=20).stdout)


def want(pid, places=PLACES):
    return [[k, places[pid][k], f"{O}{k}/#place={pid}"] for k in SITES if k in places.get(pid, {})]


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_every_site_reads_back_what_the_hub_packed_with_one_download():
    packed, odd = family_index.pack(SITES, PLACES)
    got, asked = badges({"/nyc-food/family.json": packed}, [A, B, C, A[:-2] + "AA", "ChIJshort_but_valid"])
    assert got == [want(A), want(B), want(C), [], []] and odd == 0
    assert asked == ["/nyc-food/family.json"]


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_an_index_missing_from_the_packed_file_is_read_by_itself():
    """A day the hub could not read grades.json must not take the grades off every site."""
    sites = {k: v for k, v in SITES.items() if k != "grade"}
    packed, _ = family_index.pack(sites, {p: {k: x for k, x in v.items() if k != "grade"} for p, v in PLACES.items()})
    grades = {"site": SITES["grade"], "places": {p: {"label": v["grade"]} for p, v in PLACES.items() if "grade" in v}}
    got, asked = badges({"/nyc-food/family.json": packed, "/nyc-health-grades/grades.json": grades}, [A, B, C])
    assert [sorted(g) for g in got] == [sorted(want(p)) for p in (A, B, C)]
    assert asked == ["/nyc-food/family.json", "/nyc-health-grades/grades.json"]


def test_two_places_that_share_a_key_stop_the_build():
    with pytest.raises(ValueError, match="share the key"):
        family_index.pack(SITES, {A: {"eats": "x"}, "ChIJzzzzzzzzzzzzzz" + A[-9:]: {"eats": "y"}})


def test_an_unusual_place_id_is_left_out_and_counted():
    packed, odd = family_index.pack(SITES, {**PLACES, "GhIJQWDl0CIeQUARxks3icF8U8A": {"eats": "x"}})
    assert odd == 1 and len(packed["ids"]) == 8 * 3


def test_the_published_file_holds_every_neighborhood_badge():
    """family.json and places.json are written by one build; a commit of one without the other would show here."""
    docs = ROOT / "docs"
    packed = json.loads((docs / "family.json").read_text(encoding="utf-8"))
    hood = json.loads((docs / "places.json").read_text(encoding="utf-8"))["places"]
    keys = [packed["ids"][i:i + 8] for i in range(0, len(packed["ids"]), 8)]
    assert len(set(keys)) == len(keys) == len(packed["labels"]["hood"]["at"])
    col = packed["labels"]["hood"]
    got = {k: col["values"][i - 1] for k, i in zip(keys, col["at"]) if i}
    assert got == {family_index.short(p): v["label"] for p, v in hood.items() if family_index.PACKED_ID.match(p)}
