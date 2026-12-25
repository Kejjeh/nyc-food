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
    out = subprocess.run([NODE, "-e", js], capture_output=True, text=True, check=True, timeout=20)
    return json.loads(out.stdout)


def test_the_browser_finds_the_same_shard_as_the_build():
    pids = ["ChIJV7QQ6kdZwokRax4615zpSGU", "ChIJv5QvLQddwokR8sH0Q-NHt5Q", "ChIJ--0tR8FZwokR_41VccbZu3k", "abcdefghij_-"]
    got = run(f"const P=require({json.dumps(str(DOCS / 'place.js'))});"
              f"console.log(JSON.stringify({json.dumps(pids)}.map(p=>P.shard(P.keyOf(p)))))")
    assert got == [hp.shard(p) for p in pids]


def test_the_browser_unpacks_exactly_the_rows_the_build_packed():
    """One column out of step would show one restaurant's grade and neighborhood under another's name."""
    rows = [["Joe's Pizza", "ChIJV7QQ6kdZwokRax4615zpSGU", 0, "Pizza", ["Grade A", "4.5★"]],
            ["No Page", None, -1, "", ["Omakase list"], "https://kejjeh.github.io/omakase/omakase/"],
            ["Khao Kang", "ChIJ--0tR8FZwokR_41VccbZu3k", 1, "Thai", ["4.5★"]], ["Nowhere", None, 1, "Pizza", []]]
    packed = hp.pack_search({"_doc": "", "hoods": [], "rows": rows})
    assert "rows" not in packed and len(packed["ids"]) == 8 * len(rows)
    got = run(f"const S=require({json.dumps(str(DOCS / 'search.js'))});"
              f"console.log(JSON.stringify(S.unpack({json.dumps(packed)})))")
    assert got == [[r[0], r[1] and r[1][-9:-1], r[2], r[3], r[4], r[5] if len(r) > 5 else None] for r in rows]
    with pytest.raises(ValueError, match="told apart"):
        hp.pack_search({"rows": [rows[0], ["Twin", "ChIJxxxxxxxxxxxxxx" + rows[0][1][-9:], 0, "", []]]})


def test_search_ranks_a_name_match_above_a_cuisine_or_neighborhood_match():
    idx = {"hoods": [["West Village", "Manhattan", "west-village"], ["Greenpoint", "Brooklyn", "greenpoint"]],
           "rows": [["Joe's Pizza", "ChIJaaaaaaaaaaaaaaaaaaaa", 0, "Pizza", ["Pizza #1", "Grade A"]],
                    ["Pizzeria Uno", "ChIJbbbbbbbbbbbbbbbbbbbb", 1, "Pizza", []],
                    ["Café Ñandú", None, 1, "", ["Omakase list"], "https://kejjeh.github.io/omakase/omakase/"],
                    ["Bad", None, 1, "", [], "https://evil.example/"]]}
    js = (f"const S=require({json.dumps(str(DOCS / 'search.js'))});const p=S.prepare({json.dumps(hp.pack_search(idx))});"
          "const n=(q)=>S.search(p,q,10).rows.map(r=>r.name);"
          "console.log(JSON.stringify({pizz:n('pizz'),village:n('pizza west'),accent:n('cafe nandu'),"
          "hood:S.search(p,'green',5).hoods.map(h=>h.slug),none:n('zzz'),"
          "url:S.rowUrl('../',p.rows[0]),off:S.rowUrl('',p.rows[3]),own:S.rowUrl('',p.rows[2])}))")
    got = run(js)
    assert got["pizz"] == ["Pizzeria Uno", "Joe's Pizza"]       # name prefix beats a later word
    assert got["village"] == ["Joe's Pizza"]                      # cuisine + neighborhood words
    assert got["accent"] == ["Café Ñandú"] and got["none"] == []
    assert got["hood"] == ["greenpoint"]
    assert got["url"] == "../p/?k=aaaaaaaa"
    assert got["off"] is None and got["own"] == "https://kejjeh.github.io/omakase/omakase/"


def test_search_reads_how_people_ask():
    """"thai in queens" found 2 places because "in" had to match something, "michelin" and "happy hour" found
    none though the results show those tags, and a name spaced another way ("difara") found none."""
    idx = {"hoods": [["Elmhurst", "Queens", "elmhurst"], ["West Village", "Manhattan", "west-village"]],
           "rows": [["Khao Kang", "ChIJaaaaaaaaaaaaaaaaaaaa", 0, "Thai", ["Grade B", "4.5★", "Bib Gourmand"]],
                    ["L'Artusi", "ChIJbbbbbbbbbbbbbbbbbbbb", 1, "Italian", ["Grade A", "4.6★", "Happy hour from $9"]],
                    ["Di Fara Pizza", "ChIJcccccccccccccccccccc", 1, "Pizza", ["Pizza #45"]],
                    ["Empire Steakhouse", "ChIJdddddddddddddddddddd", 1, "Steak", ["One Michelin star"]],
                    ["Old Steak House", "ChIJeeeeeeeeeeeeeeeeeeee", 1, "Steak", []]]}
    qs = ["thai in queens", "bib gourmand in elmhurst", "happy hour", "difara", "l artusi", "steak house", "michelin",
          "45", "grade a", "in"]
    got = run(f"const S=require({json.dumps(str(DOCS / 'search.js'))});const p=S.prepare({json.dumps(hp.pack_search(idx))});"
              f"console.log(JSON.stringify({json.dumps(qs)}.map(q=>S.search(p,q,10).rows.map(r=>r.name))))")
    assert dict(zip(qs, got)) == {
        "thai in queens": ["Khao Kang"], "bib gourmand in elmhurst": ["Khao Kang"], "happy hour": ["L'Artusi"],
        "difara": ["Di Fara Pizza"], "l artusi": ["L'Artusi"],
        "steak house": ["Old Steak House", "Empire Steakhouse"],     # the name as typed first
        "michelin": ["Empire Steakhouse"],
        "45": [], "grade a": [], "in": []}                           # ratings, ranks and grades are not words to find


def test_place_page_wording():
    js = (f"const P=require({json.dumps(str(DOCS / 'place.js'))});console.log(JSON.stringify(["
          "P.days(['mon','tue','wed','thu','fri']),P.days(['sat','sun']),P.days(['mon','tue','wed','thu','fri','sat','sun']),"
          "P.hours(null,'19:00'),P.hours('16:00','18:30'),P.money(9),P.money(7.5),"
          "P.rwLine({season:'Summer 2026',ends:'2026-09-06',in:true,prices:['$60'],meals:['dinner']},'2026-12-10'),"
          "P.rwLine({season:'Summer 2026',ends:'2026-09-06',in:false},'2026-12-10'),"
          "P.idFrom('?id=ChIJaaaaaaaaaa',''),P.idFrom('','#place=ChIJbbbbbbbbbb'),P.idFrom('?id=<script>',''),"
          "P.keyFrom('?id=ChIJ0Zb6HANZwokRnGIntPyqjLQ',''),P.keyFrom('?k=IntPyqjL',''),P.keyFrom('?k=<b>',''),"
          "P.nycDate(new Date('2026-09-07T01:00:00Z'))]))")
    assert run(js) == ["Mon–Fri", "Sat, Sun", "Every day", "until 7 PM", "4 PM–6:30 PM", "$9", "$7.50",
                       "Took part in Summer 2026 Restaurant Week ($60 dinner). That season ended Sep 6, 2026.",
                       "Not part of Summer 2026 Restaurant Week.", "ChIJaaaaaaaaaa", "ChIJbbbbbbbbbb", None,
                       "IntPyqjL", "IntPyqjL", None,
                       "2026-09-06"]      # 9 PM on the season's last evening


# Just enough of a page for search.js to start its box: `input.type(text)` types and waits out the debounce.
FAKE_PAGE = """
const node = () => ({ hidden: true, value: '', textContent: '', kids: [], on: {}, dataset: { root: '' },
  addEventListener(type, fn) { this.on[type] = fn; }, append(...k) { this.kids.push(...k); },
  replaceChildren(...k) { this.kids = k; } });
const text = (n) => (n.textContent || '') + (n.kids || []).map(text).join('|');
const input = node(), out = node(), box = node();
box.querySelector = (s) => (s === 'input' ? input : out);
input.type = async (v) => { input.value = v; input.on.input(); await new Promise((r) => setTimeout(r, 120)); };
globalThis.document = { readyState: 'complete', querySelector: () => box, createElement: node };
globalThis.location = { search: '' };
"""


def test_a_search_index_that_fails_to_load_says_so_and_is_tried_again():
    """A failed fetch once made render() and load() call each other forever: the first letter typed froze the tab."""
    idx = {"hoods": [], "rows": [["Joe's Pizza", "ChIJaaaaaaaaaaaaaaaaaaaa", -1, "Pizza", []]]}
    got = run(FAKE_PAGE + f"""
let calls = 0;
globalThis.fetch = async () => {{
  calls += 1;
  if (calls === 1) throw new TypeError('offline');
  if (calls === 2) return {{ ok: false, status: 503 }};
  return {{ ok: true, json: async () => ({json.dumps(hp.pack_search(idx))}) }};
}};
require({json.dumps(str(DOCS / 'search.js'))});
(async () => {{
  const seen = [];
  for (const q of ['p', 'pi', 'piz', 'pizz']) {{ await input.type(q); seen.push([calls, out.hidden, text(out)]); }}
  console.log(JSON.stringify(seen));
}})();""")
    down = "Search is not available right now."
    assert got[0] == [1, False, down] and got[1] == [2, False, down]     # says so, and each new letter tries again
    assert got[2][0] == 3 and "Joe's Pizza" in got[2][2] and down not in got[2][2]
    assert got[3][0] == 3                                                # loaded once, not fetched again
