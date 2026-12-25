---
name: verify
description: Prove that a change to NYC Food works end to end, from the other sites' files to the running pages. Use after any change to hub/, config/ or the hand-written files in docs/ (hub.js, search.js, place.js, family.js), before opening or merging a PR, when reviewing someone else's PR, and whenever you are about to say that the site works.
---

# Verify NYC Food

`python -m pytest` checks the build and the pure parts of the scripts. Nothing there opens a finished page, so a search box that never opens or a link to the wrong folder passes all of it. This does open them.

## 1. Build and use the site offline (about 3 seconds)

```bash
node .claude/skills/verify/verify.mjs
```

It runs the real `python -m hub build` on made-up copies of the other sites' files, in a scratch copy, and opens the real pages that come out. It filters the neighborhoods, searches, presses Enter, follows a link from another site, reads three restaurant pages and two neighborhood pages, and tries a restaurant nobody lists. Then it opens the committed pages: every neighborhood link and eight restaurants from the search index.

Pass: the last line is `VERIFY PASSED`. Exit 2 means a tool is missing; the message says which and how to get it.

When it fails, decide which of the two is wrong before editing either:

- **The site:** fix it. Never fix a generated page by hand; fix `hub/` and rebuild.
- **The expectation,** because behaviour was meant to change: work the new answer out by hand from the rows in `world.mjs`. Never copy what the page printed.

If your change reads a new file or field from another site, add it to `world.mjs` and `verify.mjs` in the same PR. An address the run doesn't know fails it and is named.

## 2. Run the tests

`python -m pytest -q`

## 3. Check the real sources

`python -m hub build --check` (network, free, writes nothing). Read the report: a count that jumped or fell is news from another site or a bug here. Skip it if this session can't reach kejjeh.github.io, and say so.

## 4. Look at it, for anything visible

Step 1 has no layout engine. It cannot see CSS, dark mode, map tiles or whether a page's Content-Security-Policy blocks something. For a change to markup, styles or the policy, open the pages in whatever real browser this session has.

- `python -m http.server -d docs 8000`, then `/`, one page under `/n/`, and one restaurant from the search box.
- Check a wide window and a phone width (375x812), light and dark.
- If the browser can't reach localhost, look at the live site after the merge and say that is what you did.

## 5. Report

Say which steps ran, on which commit, and paste the last lines of step 1. Name anything you didn't check, such as "no real browser here, so layout is unchecked". A step you skipped is not a pass.
