# Product principles

What NYC Food is for, and how to choose when two good options conflict. The reasons are in `docs/adr/`.

Lines marked **(inferred)** were read from the code and history, not from anything the owner wrote. Owner: correct or delete them.

## Who it is for

Someone who wants to eat in New York and would otherwise have to open six sites. It answers two questions:

1. What do all these sites know about this one restaurant?
2. What is good in this neighborhood?

It is a personal, non-commercial tool.

## Principles

1. **A front door, not another guide.** It regroups what the sites already publish. It scores nothing and adds no opinion.
2. **Rankings are never combined.** Each site keeps its own section, order and label. Badges sit side by side.
3. **Every figure says whose it is** and links back to that site.
4. **One restaurant, one place.** The Google place_id joins the sites, never the name. An untrusted match carries no place_id and gets no page here.
5. **Disagreement is shown, not settled.** A place is marked closed only when some site says closed and none lists it as open.
6. **Say what is missing.** A restaurant page names the sites that don't list it. The build counts every row it left out.
7. **Yesterday's site beats a broken one.** If a required source fails, or a fifth of the places vanish, the build stops and the old pages stay.
8. **Free to run.** No key, no Google call, no server. **(inferred)**

## Owner's calls

Change these only when the owner says so.

- Never blending the rankings into one score.
- Which sites are in the family, and their descriptions (`config/sites.json`). **(inferred)**
- Running the build with `--allow-shrink`.

## Out of scope

- Fixing another site's data. Report it there; the next daily build picks it up. **(inferred)**
- Reading anything a site has not published.
- Booking, accounts or saved lists on a server. **(inferred)**
