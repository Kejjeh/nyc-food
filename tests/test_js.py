"""search.js and place.js pure parts, run under node (skipped without node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hub import profiles as hp

DOCS = Path(__file__).resolve().parent.parent / "docs"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="node not installed")


def run(js: str):
    out = subprocess.run([NODE, "-e", js], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_the_browser_finds_the_same_shard_as_the_build():
    pids = ["ChIJV7QQ6kdZwokRax4615zpSGU", "ChIJv5QvLQddwokR8sH0Q-NHt5Q", "ChIJ--0tR8FZwokR_41VccbZu3k", "abcdefghij_-"]
    got = run(f"const P=require({json.dumps(str(DOCS / 'place.js'))});"
              f"console.log(JSON.stringify({json.dumps(pids)}.map(P.shard)))")
    assert got == [hp.shard(p) for p in pids]


def test_search_ranks_a_name_match_above_a_cuisine_or_neighborhood_match():
    idx = {"hoods": [["West Village", "Manhattan", "west-village"], ["Greenpoint", "Brooklyn", "greenpoint"]],
           "rows": [["Joe's Pizza", "ChIJaaaaaaaaaaaaaaaaaaaa", 0, "Pizza", ["Pizza #1", "Grade A"]],
                    ["Pizzeria Uno", "ChIJbbbbbbbbbbbbbbbbbbbb", 1, "Pizza", []],
                    ["Café Ñandú", None, 1, "", ["Omakase list"], "https://kejjeh.github.io/omakase/omakase/"],
                    ["Bad", None, 1, "", [], "https://evil.example/"]]}
    js = (f"const S=require({json.dumps(str(DOCS / 'search.js'))});const p=S.prepare({json.dumps(idx)});"
          "const n=(q)=>S.search(p,q,10).rows.map(r=>r.name);"
          "console.log(JSON.stringify({pizz:n('pizz'),village:n('pizza west'),accent:n('cafe nandu'),"
          "hood:S.search(p,'green',5).hoods.map(h=>h.slug),none:n('zzz'),"
          "url:S.rowUrl('../',p.rows[0]),off:S.rowUrl('',p.rows[3]),own:S.rowUrl('',p.rows[2])}))")
    got = run(js)
    assert got["pizz"] == ["Pizzeria Uno", "Joe's Pizza"]       # name prefix beats a later word
    assert got["village"] == ["Joe's Pizza"]                      # cuisine + neighborhood words
    assert got["accent"] == ["Café Ñandú"] and got["none"] == []
    assert got["hood"] == ["greenpoint"]
    assert got["url"] == "../p/?id=ChIJaaaaaaaaaaaaaaaaaaaa"
    assert got["off"] is None and got["own"] == "https://kejjeh.github.io/omakase/omakase/"


def test_place_page_wording():
    js = (f"const P=require({json.dumps(str(DOCS / 'place.js'))});console.log(JSON.stringify(["
          "P.days(['mon','tue','wed','thu','fri']),P.days(['sat','sun']),P.days(['mon','tue','wed','thu','fri','sat','sun']),"
          "P.hours(null,'19:00'),P.hours('16:00','18:30'),P.money(9),P.money(7.5),"
          "P.rwLine({season:'Summer 2026',ends:'2026-09-06',in:true,prices:['$60'],meals:['dinner']},'2026-12-10'),"
          "P.rwLine({season:'Summer 2026',ends:'2026-09-06',in:false},'2026-12-10'),"
          "P.idFrom('?id=ChIJaaaaaaaaaa',''),P.idFrom('','#place=ChIJbbbbbbbbbb'),P.idFrom('?id=<script>','')]))")
    assert run(js) == ["Mon–Fri", "Sat, Sun", "Every day", "until 7 PM", "4 PM–6:30 PM", "$9", "$7.50",
                       "Took part in Summer 2026 Restaurant Week ($60 dinner). That season ended Sep 6, 2026.",
                       "Not part of Summer 2026 Restaurant Week.", "ChIJaaaaaaaaaa", "ChIJbbbbbbbbbb", None]
