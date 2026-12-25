// place.js: the one restaurant page (p/?id=<place_id>, ADR 0002; from the search box, p/?k=<key>).
// Reads the place's shard p/d/<xx>.json (FNV-1a of the place_id's key, as hub/profiles.py computes it)
// and draws one block per site, each with that site's own figures and a link back. Nothing is
// combined into a new score. Text goes in with textContent; only https links are made.
// Pure parts are on window.HubPlace and tested under node (tests/test_js.py).
(function (root) {
  'use strict';
  const SHARDS = 256;
  const PLACE_ID = /^[A-Za-z0-9_-]{10,300}$/;
  const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
  const DAY_NAME = { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri', sat: 'Sat', sun: 'Sun' };

  // The 8 characters before a place_id's last: what the search index names a place by.
  function keyOf(pid) { return pid.slice(-9, -1); }

  function shard(key) {
    let h = 0x811c9dc5;
    for (let i = 0; i < key.length; i++) {
      h ^= key.charCodeAt(i) & 0xff;
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return (h % SHARDS).toString(16).padStart(2, '0');
  }

  function idFrom(search, hash) {
    const q = new URLSearchParams(search || '').get('id');
    const m = /^#place=([A-Za-z0-9_-]+)$/.exec(hash || '');
    const pid = q || (m && m[1]) || '';
    return PLACE_ID.test(pid) ? pid : null;
  }

  // The key of the place asked for: `?k=` as it is, or the place_id's.
  function keyFrom(search, hash) {
    const k = new URLSearchParams(search || '').get('k');
    if (/^[A-Za-z0-9_-]{8}$/.test(k || '')) return k;
    const pid = idFrom(search, hash);
    return pid && keyOf(pid);
  }

  function isHttps(u) { return typeof u === 'string' && /^https:\/\//.test(u); }

  function days(list) {
    const d = (list || []).filter((x) => DAYS.includes(x));
    if (!d.length) return '';
    if (d.length === 7) return 'Every day';
    const idx = d.map((x) => DAYS.indexOf(x)).sort((a, b) => a - b);
    const run = idx.every((v, i) => i === 0 || v === idx[i - 1] + 1);
    if (run && idx.length > 2) return `${DAY_NAME[DAYS[idx[0]]]}–${DAY_NAME[DAYS[idx[idx.length - 1]]]}`;
    return idx.map((i) => DAY_NAME[DAYS[i]]).join(', ');
  }

  function clock(t) {
    const m = /^(\d{1,2}):(\d{2})$/.exec(t || '');
    if (!m) return '';
    let h = Number(m[1]);
    const ap = h >= 12 && h < 24 ? 'PM' : 'AM';
    h = h % 12 || 12;
    return m[2] === '00' ? `${h} ${ap}` : `${h}:${m[2]} ${ap}`;
  }

  function hours(start, end) {
    if (start && end) return `${clock(start)}–${clock(end)}`;
    if (end) return `until ${clock(end)}`;
    if (start) return `from ${clock(start)}`;
    return '';
  }

  function money(n) { return typeof n === 'number' ? `$${Number.isInteger(n) ? n : n.toFixed(2)}` : ''; }

  // New York's date: UTC is already tomorrow there every evening, which ended a season hours early.
  function nycDate(now) { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(now); }

  function longDate(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
    if (!m) return '';
    const mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][Number(m[2]) - 1];
    return `${mon} ${Number(m[3])}, ${m[1]}`;
  }

  // Restaurant Week: in the season or not, and whether the season is over (judged today, in the browser).
  function rwLine(rw, todayIso) {
    if (!rw || !rw.season) return '';
    const over = rw.ends && todayIso > rw.ends;
    if (!rw.in) return `Not part of ${rw.season} Restaurant Week.`;
    const what = [(rw.prices || []).join(' / '), (rw.meals || []).join(' and ')].filter(Boolean).join(' ');
    return `Took part in ${rw.season} Restaurant Week${what ? ` (${what})` : ''}.` +
      (rw.ends ? (over ? ` That season ended ${longDate(rw.ends)}.` : ` Runs until ${longDate(rw.ends)}.`) : '');
  }

  function recognition(x) {
    const src = { michelin: 'Michelin', james_beard: 'James Beard', nyt: 'New York Times' }[x.source] || x.source || '';
    let level = String(x.level || '').replace(/_/g, ' ');
    if (x.source === 'nyt' && /100 best/.test(level)) level = `Top 100${x.rank ? `, #${x.rank}` : ''}`;
    return [src, level, x.award, x.year].filter(Boolean).join(' · ');
  }

  const api = { shard, keyOf, idFrom, keyFrom, days, clock, hours, money, rwLine, recognition, longDate, nycDate };
  root.HubPlace = api;
  if (typeof module !== 'undefined') module.exports = api;
  if (typeof document === 'undefined') return;

  // ---- the page ----
  function el(tag, cls, ...kids) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    for (const k of kids) if (k != null && k !== '') e.append(k);
    return e;
  }
  function link(text, url) {
    if (!isHttps(url)) return document.createTextNode(text);
    const a = el('a', null, text);
    a.href = url;
    if (!url.startsWith('https://kejjeh.github.io/')) { a.rel = 'noopener'; a.target = '_blank'; }
    return a;
  }
  function block(title, siteName, siteUrl, ...body) {
    const h = el('h2', null, title);
    if (siteName) h.append(' ', el('span', 'from', 'from ', link(siteName, siteUrl)));
    return el('section', 'block', h, ...body);
  }
  function dl(pairs) {
    const d = el('dl', 'facts');
    for (const [k, v] of pairs) if (v != null && v !== '') d.append(el('dt', null, k), el('dd', null, v));
    return d;
  }

  function draw(p, pid) {
    const today = nycDate(new Date());
    document.title = `${p.name} · NYC Food`;
    document.getElementById('pname').textContent = p.name;
    document.getElementById('crumb').textContent = p.borough || 'Restaurant';
    const sub = document.getElementById('psub');
    sub.replaceChildren();
    const bits = [];
    if (p.cuisine) bits.push(document.createTextNode(p.cuisine));
    if (p.hood) {
      const a = el('a', null, p.hood.name);
      a.href = `../n/${encodeURIComponent(p.hood.slug)}/#place=${encodeURIComponent(pid)}`;
      bits.push(a);
    }
    if (p.address) bits.push(document.createTextNode(p.address));
    bits.forEach((b, i) => { if (i) sub.append(' · '); sub.append(b); });
    if (p.also && p.also.length) sub.append(el('span', 'also', ` Also listed as ${p.also.join(', ')}.`));

    const main = document.getElementById('place');
    main.replaceChildren();
    const grid = el('div', 'pgrid');
    const col = el('div', 'blocks');
    const side = el('aside', 'side');
    grid.append(col, side);
    main.append(grid);

    // At a glance: each site's headline figure, side by side, never added up.
    const chips = el('ul', 'chips');
    const chip = (label, url) => chips.append(el('li', null, link(label, url)));
    if (p.closed) chip('Closed');
    if (p.grade && p.grade.label) chip(p.grade.label, p.grade.url);
    if (p.eats && p.eats.rating != null) chip(`Google ${p.eats.rating.toFixed(1)}★`, p.eats.url);
    for (const r of p.rankings || []) if (!r.closed) chip(`#${r.rank} of ${r.of} · ${r.list}`, r.url);
    if (p.roster && p.roster.honor) chip(p.roster.honor, p.roster.url);
    for (const h of p.happy_hours || []) if (h.cheapest != null) chip(`Happy hour from ${money(h.cheapest)}`, h.url);
    for (const d of p.deals || []) if (d.price != null) chip(`${d.meal || 'Set menu'} deal ${money(d.price)}`, d.url);
    if (p.rw && p.rw.in) chip(`Restaurant Week ${p.rw.season}`, p.rw.url);
    if (chips.children.length) col.append(chips);

    if (p.grade) {
      const g = p.grade;
      col.append(block('Health grade', g.site, g.url,
        el('p', 'big', g.grade ? `Grade ${g.grade}` : (g.label || 'No letter grade')),
        dl([['Graded', longDate(g.grade_date)], ['Last inspected', longDate(g.last_inspected)],
          ['Closed by the city', longDate(g.closed_on)], ['Status', g.pending ? 'Grade pending' : ''],
          ['City record', g.dohmh_name]])));
    }
    if (p.eats) {
      const e = p.eats;
      const stars = e.rating != null ? `${e.rating.toFixed(1)}★ on Google` + (e.reviews ? ` from ${e.reviews.toLocaleString()} reviews` : '') : '';
      const hrs = (e.hours || []).length ? el('details', null, el('summary', null, 'Hours'), el('ul', 'plain', ...e.hours.map((h) => el('li', null, h)))) : null;
      col.append(block('Ratings and facts', e.site, e.url,
        stars ? el('p', 'big', stars) : null,
        dl([['NYC Eats score', e.score != null ? e.score.toFixed(2) : ''], ['Price', e.price ? '$'.repeat(e.price) : ''],
          ['Cuisine', e.cuisine], ['Kinds', (e.categories || []).join(', ')], ['Awards', (e.awards || []).join(' · ')],
          ['Opened', longDate(e.opened)], ['Phone', e.phone]]),
        hrs,
        e.website ? el('p', null, link('Restaurant’s own site', e.website)) : null));
    }
    for (const h of p.happy_hours || []) {
      const offers = el('ul', 'plain', ...(h.offers || []).map((o) => el('li', null, `${o.item}${o.price != null ? ` · ${money(o.price)}` : ''}`)));
      col.append(block('Happy hour', h.site, h.url,
        el('p', 'big', [days(h.days), hours(h.start, h.end)].filter(Boolean).join(', ') || 'Happy hour'),
        h.where ? el('p', null, `Where: ${h.where}`) : null, offers,
        h.notes ? el('p', 'hint', h.notes) : null,
        h.proof_url ? el('p', 'hint', link('The restaurant’s own page', h.proof_url), h.checked_on ? `, checked ${longDate(h.checked_on)}` : '') : null));
    }
    for (const d of p.deals || []) {
      col.append(block('Set-menu deal', d.site, d.url,
        el('p', 'big', `${d.meal ? d.meal[0].toUpperCase() + d.meal.slice(1) : 'Set menu'} ${money(d.price)}${d.courses ? `, ${d.courses} courses` : ''}`),
        dl([['Days', days(d.days)]]), d.notes ? el('p', 'hint', d.notes) : null,
        d.proof_url ? el('p', 'hint', link('The restaurant’s own menu', d.proof_url), d.checked_on ? `, checked ${longDate(d.checked_on)}` : '') : null));
    }
    if ((p.rankings || []).length) {
      const ul = el('ul', 'plain');
      for (const r of p.rankings) {
        const extra = [r.composite != null ? `rating ${r.composite.toFixed(2)}` : '', r.sources ? `from ${r.sources}` : '',
          r.value_percentile != null ? `value ${Math.round(r.value_percentile)}th percentile` : '',
          r.closed ? 'closed' : '', r.temporarily_closed ? 'temporarily closed' : ''].filter(Boolean).join(' · ');
        ul.append(el('li', null, link(`#${r.rank} of ${r.of} on the ${r.list}`, r.url), extra ? el('span', 'hint', ` ${extra}`) : null));
      }
      col.append(block('Cuisine rankings', null, null, ul));
    }
    if (p.roster) {
      const r = p.roster;
      col.append(block('Awards', r.site, r.url,
        r.honor ? el('p', 'big', `${r.honor}${r.honor_year ? ` (${r.honor_year})` : ''}`) : null,
        dl([['Honors', r.award_count != null ? `${r.award_count}${r.first_year ? `, ${r.first_year}–${r.last_year}` : ''}` : ''],
          ['Status', r.status && r.status !== 'open' ? r.status : '']]),
        el('ul', 'plain', ...(r.recognition || []).map((x) => el('li', null, link(recognition(x), x.url))))));
    }
    if (p.rw) col.append(block('Restaurant Week', null, null, el('p', null, link(rwLine(p.rw, today), p.rw.url)),
      p.rw.reserve ? el('p', 'hint', link('Reserve', p.rw.reserve)) : null));

    const missing = [];
    if (!p.grade) missing.push('Health grades');
    if (!p.eats) missing.push('NYC Eats');
    if (!(p.rankings || []).length) missing.push('the cuisine rankings');
    if (!p.roster) missing.push('the award roster');
    if (!(p.happy_hours || []).length && !(p.deals || []).length) missing.push('NYC Deals');
    if (missing.length) col.append(el('p', 'hint', `Not on ${missing.join(', ')}.`));

    // The map: one pin, OpenStreetMap tiles, plus links out.
    if (typeof p.lat === 'number' && typeof p.lng === 'number') {
      const mapDiv = el('div', 'pmap');
      mapDiv.id = 'map';
      const gm = (p.eats && p.eats.maps_url) ||
        `https://www.google.com/maps/search/?api=1&query=${p.lat},${p.lng}&query_place_id=${encodeURIComponent(pid)}`;
      side.append(mapDiv, el('p', 'hint', link('Open in Google Maps', gm), ' · ',
        link('OpenStreetMap', `https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lng}#map=17/${p.lat}/${p.lng}`)));
      drawMap(mapDiv, p.lat, p.lng, p.name);
    }
  }

  function drawMap(div, lat, lng, name) {
    const s = document.createElement('script');
    s.src = '../vendor/leaflet-1.9.4/leaflet.js';
    s.onload = () => {
      const L = window.L;
      const m = L.map(div, { scrollWheelZoom: false }).setView([lat, lng], 16);
      m.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(m);
      L.circleMarker([lat, lng], { radius: 9, weight: 2, color: '#fff', fillColor: '#b3401e', fillOpacity: 1 })
        .addTo(m).bindTooltip(name);
    };
    document.body.append(s);
  }

  async function startPage() {
    const msg = document.getElementById('pmsg');
    const key = keyFrom(location.search, location.hash);
    if (!key) { msg.textContent = 'No restaurant chosen. Search above, or pick a neighborhood.'; return; }
    try {
      const res = await fetch(`d/${shard(key)}.json`, { cache: 'no-cache' });
      if (!res.ok) throw new Error(res.status);
      const places = await res.json();
      const pid = idFrom(location.search, location.hash) || Object.keys(places).find((id) => keyOf(id) === key);
      const p = places[pid];
      if (!p) { msg.textContent = 'None of the sites lists this restaurant (any more). Search above for it by name.'; return; }
      // One address per restaurant, the one that says which: `?k=` only gets here.
      history.replaceState(null, '', `?id=${encodeURIComponent(pid)}`);
      draw(p, pid);
    } catch (e) {
      msg.textContent = 'This restaurant could not be loaded right now.';
    }
  }

  if (document.getElementById('place')) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', startPage);
    else startPage();
  }
})(typeof window !== 'undefined' ? window : globalThis);
