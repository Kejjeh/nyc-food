# Design principles

How NYC Food should look and behave. What it is for is in `docs/PRODUCT.md`.

Lines marked **(inferred)** were read from the pages and their code, not from anything the owner wrote. Owner: correct or delete them.

## Principles

1. **Search first.** The box is large on the front page and in the header of every other page.
2. **Search forgives.** Accents, apostrophes and capitals don't matter. A name match beats a cuisine or neighborhood match, and open places come before closed ones.
3. **Headline figures, then blocks.** A restaurant page opens with one chip per site, then one block per site. **(inferred)**
4. **Show the best few and link to the rest.** Fifteen from NYC Eats and twenty-five award winners fit on a page. The heading always gives the full count.
5. **A link always lands on something.** A link from another site opens the right neighborhood, marks the restaurant and scrolls to it. An unknown one changes nothing.
6. **Every dead end says so in words.** No match, no such restaurant and "could not be loaded right now" are three different messages.

## Always

- Neighborhood pages are plain HTML and work with JavaScript off. The restaurant page needs it, and says so.
- Text and links come first; there are no photos and no logos. **(inferred)**
- Light and dark both work. The colours are the variables at the top of `docs/hub.css`.
- Results and messages that change are announced to screen readers. Arrow keys, Enter and Escape work in the search box.
- OpenStreetMap's credit stays on the map.
- No framework. Pure parts of each script are tested under node.
- `docs/family.js` and `docs/vendor/` are shared copies. Keep them identical to nyc-deals'.
- Changing a script or the stylesheet means raising `ASSET_V` in `hub/render.py`, or visitors keep the old one.
