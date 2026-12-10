# NYC Food

The front door to the owner's NYC food sites: one search box across all of them, one page per
restaurant (everything every site knows about it), and one page per neighborhood, side by side. Live at <https://kejjeh.github.io/nyc-food/>.

- [NYC Eats](https://kejjeh.github.io/nyc-eats/): the wide guide
- [Award roster](https://kejjeh.github.io/nyc-restaurants/) and [Restaurant Week](https://kejjeh.github.io/nyc-restaurants/restaurant-week.html)
- [Cuisine rankings](https://kejjeh.github.io/omakase/)
- [NYC Deals](https://kejjeh.github.io/nyc-deals/)

Nothing here is scored again and nothing calls Google: the build reads the JSON the sites
already publish and regroups it by neighborhood (`docs/adr/0001-regroup-published-json.md`).

```bash
pip install -r requirements.txt
python -m pytest -q
python -m hub build                      # reads kejjeh.github.io, writes docs/
python -m hub build --local ..           # reads sibling checkouts ../<repo>/docs/ instead
python -m http.server -d docs 8000
```

Personal, non-commercial tool.
