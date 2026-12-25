// search.js: one search box across every family site (ADR 0002).
// The index (search.json) is fetched on first use: one entry per restaurant on any site, stored
// by column (hub/profiles.py pack_search), with 8 characters of the place_id as its key.
// A row with a key opens its restaurant page (p/?k=...); one without opens its own site.
// Pure parts are on window.HubSearch and tested under node (tests/test_js.py).
(function (root) {
  'use strict';
  const KEY = /^[A-Za-z0-9_-]{8}$/;

  function fold(s) {
    return String(s == null ? '' : s).normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase()
      .replace(/&/g, ' and ').replace(/['’`.]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }

  // What the tags add to a search: "michelin", "happy hour", "restaurant week". Not the ratings, ranks and
  // prices in them, and not the health grade, which is on most rows.
  function tagWords(tags) {
    return tags.filter((t) => !/^Grade /.test(t)).join(' ').replace(/[$#]?\d[\d.,]*★?/g, ' ');
  }

  // Words that only join the others in "thai in queens".
  const JOINERS = new Set(['a', 'at', 'for', 'in', 'near', 'of', 'on', 'the', 'with']);

  // The published columns as rows: [name, key|null, neighborhood index|-1, cuisine, tags, url-when-no-key].
  function unpack(idx) {
    const n = idx.names.length;
    if (idx.ids.length !== n * 8 || [idx.hood, idx.cuisine, idx.tags].some((c) => c.length !== n)) throw new Error('search.json');
    return idx.names.map((name, i) => {
      const key = idx.ids.slice(i * 8, i * 8 + 8);
      return [name, KEY.test(key) ? key : null, idx.hood[i], idx.cuisines[idx.cuisine[i]],
        idx.tags[i].map((t) => idx.tag_names[t]), idx.urls[i]];
    });
  }

  function prepare(idx) {
    const hoods = (idx.hoods || []).map((h) => ({ name: h[0], borough: h[1], slug: h[2], f: fold(h[0]) }));
    const rows = unpack(idx).map((r) => {
      const hood = hoods[r[2]] || null;
      const f = fold(r[0]);
      return {
        name: r[0], key: r[1], hood, cuisine: r[3] || '', tags: r[4] || [], url: r[5] || null,
        f, words: f.split(' '), run: f.replace(/ /g, ''),
        ctx: fold(`${r[3] || ''} ${hood ? hood.name + ' ' + hood.borough : ''} ${tagWords(r[4] || [])}`),
      };
    });
    return { hoods, rows };
  }

  // Lower is better; -1 = no match. Name matches always beat the ones that need a cuisine, neighborhood or tag.
  function scoreRow(row, qf, qt) {
    if (row.f === qf) return 0;
    if (row.f.startsWith(qf)) return 1;
    const prefixAll = (words, ts) => ts.every((t) => words.some((w) => w.startsWith(t)));
    if (prefixAll(row.words, qt)) return 2;
    if (row.f.includes(qf)) return 3;
    // Spaced differently: "difara" for Di Fara, "l artusi" for L'Artusi, "steak house" for Steakhouse.
    const run = qf.replace(/ /g, '');
    if (run.length >= 5 && row.run.startsWith(run)) return 4;
    const said = qt.filter((t) => !JOINERS.has(t));
    if (said.length && prefixAll(row.words.concat(row.ctx.split(' ')), said)) return 5;
    if (run.length >= 5 && row.run.includes(run)) return 6;
    return -1;
  }

  function search(prep, q, limit) {
    const qf = fold(q);
    if (!qf) return { hoods: [], rows: [], total: 0 };
    const qt = qf.split(' ');
    const hoods = prep.hoods.filter((h) => qt.every((t) => h.f.split(' ').some((w) => w.startsWith(t))))
      .slice(0, 4);
    const hits = [];
    prep.rows.forEach((r, i) => {
      const s = scoreRow(r, qf, qt);
      if (s >= 0) hits.push([s, i, r]);
    });
    // Ties keep the index's order: the place more of the family lists first (hub/profiles.py).
    hits.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    return { hoods, rows: hits.slice(0, limit || 20).map((h) => h[2]), total: hits.length };
  }

  function rowUrl(base, row) {
    if (row.key) return `${base}p/?k=${row.key}`;
    return /^https:\/\/kejjeh\.github\.io\//.test(row.url || '') ? row.url : null;
  }

  const api = { fold, prepare, search, scoreRow, unpack, rowUrl };
  root.HubSearch = api;
  if (typeof module !== 'undefined') module.exports = api;
  if (typeof document === 'undefined') return;

  // ---- the box ----
  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function start() {
    const box = document.querySelector('.search[data-root]');
    if (!box) return;
    const base = box.dataset.root || '';
    const input = box.querySelector('input');
    const out = box.querySelector('.qres');
    box.hidden = false;
    let prep = null;
    let loading = null;

    // Resolves to whether the index is ready. A failure is not kept, so the next letter typed tries again.
    function load() {
      if (!loading) {
        loading = fetch(`${base}search.json`, { cache: 'no-cache' })
          .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.status))))
          .then((idx) => { prep = prepare(idx); return true; })
          .catch(() => {
            loading = null;
            out.hidden = false;
            out.replaceChildren(el('p', 'hint', 'Search is not available right now.'));
            return false;
          });
      }
      return loading;
    }

    function render() {
      const q = input.value;
      if (!fold(q)) { out.hidden = true; out.replaceChildren(); return; }
      if (!prep) { load().then((ready) => { if (ready) render(); }); return; }
      const res = search(prep, q, 20);
      const ul = el('ul');
      for (const h of res.hoods) {
        const li = el('li', 'qhood');
        const a = el('a', null, h.name);
        a.href = `${base}n/${encodeURIComponent(h.slug)}/`;
        li.append(a, el('span', 'qmeta', `Neighborhood · ${h.borough}`));
        ul.append(li);
      }
      for (const r of res.rows) {
        const url = rowUrl(base, r);
        const li = el('li');
        const a = el(url ? 'a' : 'span', 'qname', r.name);
        if (url) a.href = url;
        const where = [r.hood && r.hood.name, r.cuisine].filter(Boolean).join(' · ');
        li.append(a);
        if (where) li.append(el('span', 'qmeta', where));
        if (r.tags.length) {
          const t = el('span', 'qtags');
          for (const tag of r.tags.slice(0, 4)) t.append(el('span', 'tag', tag));
          li.append(t);
        }
        ul.append(li);
      }
      const n = res.hoods.length + res.rows.length;
      const note = n ? (res.total > res.rows.length ? `Top ${res.rows.length} of ${res.total.toLocaleString()} restaurants` : '')
        : 'Nothing by that name on any of the sites.';
      out.replaceChildren(...(note ? [el('p', 'hint', note)] : []), ul);
      out.hidden = false;
    }

    let timer = 0;
    input.addEventListener('focus', load, { once: true });
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(render, 60); });
    input.addEventListener('keydown', (e) => {
      const links = [...out.querySelectorAll('a')];
      if (e.key === 'Enter' && links[0]) { e.preventDefault(); location.href = links[0].href; }
      if (e.key === 'ArrowDown' && links[0]) { e.preventDefault(); links[0].focus(); }
      if (e.key === 'Escape') { input.value = ''; render(); }
    });
    out.addEventListener('keydown', (e) => {
      const links = [...out.querySelectorAll('a')];
      const i = links.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' && i < links.length - 1) { e.preventDefault(); links[i + 1].focus(); }
      if (e.key === 'ArrowUp') { e.preventDefault(); (i > 0 ? links[i - 1] : input).focus(); }
      if (e.key === 'Escape') input.focus();
    });
    const q = new URLSearchParams(location.search).get('q');
    if (q) { input.value = q; render(); }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})(typeof window !== 'undefined' ? window : globalThis);
