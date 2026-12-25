"""python -m hub build [--local DIR] [--check] [--allow-shrink]"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import build as hb
from . import family_index
from . import profiles as hp
from . import render
from .sources import Fetcher, SourceError, load_all

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SHRINK = 0.20   # refuse to publish 20% fewer placed restaurants: that is an upstream outage, not news


def _write(path: Path, text: str) -> bool:
    """Write only when the content changed, so a no-op build leaves git clean."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


def cmd_build(args) -> int:
    fetcher = Fetcher(local_root=Path(args.local).resolve() if args.local else None)
    try:
        inputs = load_all(fetcher)
    except SourceError as e:
        print(f"STOP: a required source could not be read: {e}", file=sys.stderr)
        return 2
    for line in fetcher.log:
        print(line)
    result = hb.build(inputs)
    print("placed:", json.dumps(result["report"], indent=1))
    print(f"neighborhoods: {len(result['hoods'])}, places in the index: {len(result['places'])}")
    profiles, search = hp.build_profiles(inputs, result)
    print(f"restaurant pages: {len(profiles)}, search rows: {len(search['rows'])}"
          f" ({sum(1 for r in search['rows'] if r[1] is None)} with no place_id link to their own site)")

    prev_file = DOCS / "places.json"
    if prev_file.is_file() and not args.allow_shrink:
        prev = len(json.loads(prev_file.read_text(encoding="utf-8")).get("places", {}))
        if prev and len(result["places"]) < prev * (1 - SHRINK):
            print(f"STOP: the place index would shrink from {prev} to {len(result['places'])} (>20%). "
                  "A source is probably broken; rerun with --allow-shrink only if the drop is real.",
                  file=sys.stderr)
            return 3
    if args.check:
        print("check only: nothing written")
        return 0

    cards = [c for c in json.loads((ROOT / "config" / "sites.json").read_text(encoding="utf-8"))["sites"]
             if not c.get("needs") or c["needs"] in inputs["extras"]]
    changed = 0
    keep = set()
    for h in result["hoods"]:
        keep.add(h.slug)
        changed += _write(DOCS / "n" / h.slug / "index.html",
                          render.hood_page(h, result["order"], result["sites"], result["as_of"]))
    for old in (DOCS / "n").iterdir() if (DOCS / "n").is_dir() else []:
        if old.is_dir() and old.name not in keep:
            shutil.rmtree(old)
            changed += 1
    changed += _write(DOCS / "index.html", render.landing(result, cards))
    places = {
        "_doc": "place_id -> its neighborhood page on the NYC Food hub. Built by `python -m hub build`; "
                "do not hand-edit. Same shape as every extra index family.js merges (site + places[pid].label).",
        "as_of": result["as_of"],
        "site": {"name": "NYC Food by neighborhood", "url": hb.HUB_URL + "#place={place_id}"},
        "places": result["places"],
    }
    changed += _write(DOCS / "places.json", json.dumps(places, indent=0, sort_keys=False, ensure_ascii=False) + "\n")
    sites, known = hb.merged_index(inputs["links"], {**inputs["extras"], "hood": places})
    family, odd = family_index.pack(sites, known)
    family = {"_doc": "Every badge the family's sites show, packed for docs/family.js. Built by "
                      "`python -m hub build` (hub/family_index.py); do not hand-edit.",
              "as_of": result["as_of"], **family}
    changed += _write(DOCS / "family.json", json.dumps(family, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"badges for {len(known) - odd} places in family.json"
          + (f"; {odd} left out for an unusual place_id" if odd else ""))
    hoods = {
        "_doc": "Every neighborhood page: NTA 2020 code, name, borough, slug and per-site totals. Generated.",
        "as_of": result["as_of"],
        "neighborhoods": [{"code": h.code, "name": h.name, "borough": h.borough, "slug": h.slug,
                           "totals": h.totals} for h in result["hoods"]],
    }
    changed += _write(DOCS / "neighborhoods.json", json.dumps(hoods, indent=1, ensure_ascii=False) + "\n")
    changed += _write(DOCS / "search.json", json.dumps(hp.pack_search(search), ensure_ascii=False, separators=(",", ":")) + "\n")
    changed += _write(DOCS / "p" / "index.html", render.place_page(result["as_of"]))
    for name, chunk in hp.shards(profiles).items():
        changed += _write(DOCS / "p" / "d" / f"{name}.json",
                          json.dumps(chunk, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")
    print(f"files changed: {changed}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hub")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="read every site's published JSON and write docs/")
    b.add_argument("--local", metavar="DIR", help="read <DIR>/<repo>/docs/... instead of kejjeh.github.io")
    b.add_argument("--check", action="store_true", help="build and report, write nothing")
    b.add_argument("--allow-shrink", action="store_true", help="publish even if 20%% fewer places were placed")
    args = p.parse_args(argv)
    return cmd_build(args)


if __name__ == "__main__":
    sys.exit(main())
