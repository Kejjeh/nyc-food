// hub.js: the two things the static pages can't do alone.
//  1. Front page: filter the neighborhood list as you type.
//  2. `#place=<place_id>` (the link family.js puts on every site's cards): on the front page,
//     look the place up in places.json and go to its neighborhood page; on a neighborhood page,
//     highlight that restaurant. An unknown place_id is ignored, never an error.
(function () {
  'use strict';
  const placeOf = () => (window.Family ? window.Family.placeFromHash(location.hash) : null);
  const isHood = !!document.querySelector('section.site');

  function highlight() {
    document.querySelectorAll('li.hit').forEach((li) => li.classList.remove('hit'));
    const pid = placeOf();
    if (!pid) return;
    const hits = [...document.querySelectorAll('li[data-place]')].filter((li) => li.dataset.place === pid);
    hits.forEach((li) => li.classList.add('hit'));
    if (hits[0]) hits[0].scrollIntoView({ block: 'center' });
  }

  async function jump() {
    const pid = placeOf();
    if (!pid) return;
    try {
      const res = await fetch('places.json', { cache: 'no-cache' });
      if (!res.ok) return;
      const hit = ((await res.json()).places || {})[pid];
      if (hit && /^[a-z0-9-]+$/.test(hit.hood)) location.replace(`n/${hit.hood}/#place=${encodeURIComponent(pid)}`);
    } catch (e) { /* stay on the front page */ }
  }

  function filter() {
    const q = document.getElementById('hoodq');
    if (!q) return;
    q.hidden = false;
    const fold = (s) => s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
    q.addEventListener('input', () => {
      const v = fold(q.value.trim());
      let shown = 0;
      document.querySelectorAll('section.boro').forEach((sec) => {
        let n = 0;
        sec.querySelectorAll('li').forEach((li) => {
          const ok = !v || fold(li.dataset.name || '').includes(v);
          li.hidden = !ok;
          if (ok) n++;
        });
        sec.hidden = n === 0;
        shown += n;
      });
      document.getElementById('noHood').hidden = shown > 0;
    });
  }

  if (isHood) {
    highlight();
    addEventListener('hashchange', highlight);
  } else {
    filter();
    jump();
    addEventListener('hashchange', jump);
  }
})();
