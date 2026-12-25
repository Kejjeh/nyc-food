// Runs the real build on the invented files in world.mjs, then opens the real
// pages it wrote and uses them the way a person would. Then opens the pages that
// are committed now.
//
//   node .claude/skills/verify/verify.mjs
//
// Offline and free. There is no layout engine here, so it cannot see CSS; SKILL.md
// step 4 covers that. Exit 0 all passed, 1 a check failed, 2 a tool is missing.
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Browser, loadJsdom, reporter } from './rig.mjs';
import { EXPECTED, ID, NOW, PUBLISHED } from './world.mjs';

process.exitCode = 1;       // until done() says otherwise: a run that dies early has not passed
process.env.TZ = 'UTC';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const BASE = 'https://kejjeh.github.io/nyc-food/';
const jsdom = loadJsdom('nyc-food');
const python = [process.env.PYTHON, 'python3', 'python'].filter(Boolean).find((p) => spawnSync(p, ['-c', 'import dataclasses']).status === 0);
if (!python) { console.error('Python 3.13 is missing (set PYTHON to its path).'); process.exit(2); }

const report = reporter();
const { check } = report;
const scratch = mkdtempSync(join(tmpdir(), 'nyc-food-verify-'));
const built = join(scratch, 'hub-copy');
try {
  if (build()) { await frontPage(); await restaurantPage(); await neighborhoodPage(); }
  await committedPages();
} catch (e) {
  check('the run gets to the end', false, e?.stack || e);
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
report.done();

/* ---------- the build ---------- */

function build() {
  report.title('Build the hub from invented sites');
  // The build writes beside itself, so a scratch copy keeps the repo clean. docs/ starts with the hand-written files only.
  for (const d of ['hub', 'config']) cpSync(join(ROOT, d), join(built, d), { recursive: true });
  mkdirSync(join(built, 'data')); mkdirSync(join(built, 'docs'));
  symlinkSync(join(ROOT, 'data', 'geo'), join(built, 'data', 'geo'), 'junction');
  for (const f of ['family.js', 'hub.js', 'hub.css', 'search.js', 'place.js', 'vendor']) cpSync(join(ROOT, 'docs', f), join(built, 'docs', f), { recursive: true });
  const sites = join(scratch, 'sites');
  for (const [path, body] of Object.entries(PUBLISHED)) {
    mkdirSync(dirname(join(sites, path)), { recursive: true });
    writeFileSync(join(sites, path), JSON.stringify(body));
  }
  const hub = () => spawnSync(python, ['-m', 'hub', 'build', '--local', sites], { cwd: built, encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
  const run = hub();
  check('python -m hub build finishes', run.status === 0, run.stderr);
  if (run.status !== 0) return false;
  check('it counts what it left out', ['"roster: closed, left out": 1', '"roster: no neighborhood": 1', '"omakase: closed, left out": 1'].every((s) => run.stdout.includes(s)), run.stdout);
  check('a second run changes nothing', hub().stdout.includes('files changed: 0'));
  const eats = join(sites, 'nyc-eats/docs/data/restaurants.json');
  renameSync(eats, `${eats}.gone`);
  const broken = hub();
  check('a missing site stops the build and leaves the pages alone', broken.status === 2 && existsSync(join(built, 'docs', 'n', 'greenpoint', 'index.html')), `exit ${broken.status}`);
  return true;
}

/* ---------- the pages ---------- */

function browser(docs, now = NOW) { return new Browser(jsdom, { base: BASE, dirs: [docs], now, report }); }
function same(name, got, want) { check(name, JSON.stringify(got) === JSON.stringify(want), JSON.stringify(got)); }
async function settle() { await new Promise((r) => setTimeout(r, 60)); }
function results(page) { return page.$$('#qres li').map((li) => page.text(li.querySelector('a, .qname'))); }

async function frontPage() {
  report.title('Search and filter from the front page');
  const b = browser(join(built, 'docs'));
  let page = await b.open(BASE);
  same('each neighborhood says what it has', Object.fromEntries(page.$$('.boro li').map((li) => [page.text(li.querySelector('a')), page.text(li.querySelector('.sum'))])), EXPECTED.summaries);
  check(EXPECTED.placed, page.text('.hint').startsWith(EXPECTED.placed), page.text('.hint'));
  check('every site has a card, health grades included', page.$$('.card').length === JSON.parse(readFileSync(join(ROOT, 'config', 'sites.json'), 'utf8')).sites.length, page.$$('.card').length);
  same('no link leads nowhere', b.deadLinks(), []);

  const shown = () => page.$$('.boro').filter((s) => !s.hidden).flatMap((s) => [...s.querySelectorAll('li')]).filter((li) => !li.hidden).map((li) => page.text(li.querySelector('a')));
  page.set('#hoodq', 'green');
  same('typing narrows the neighborhoods', shown(), ['Greenpoint']);
  page.set('#hoodq', 'zzz');
  check('and says when there is none', shown().length === 0 && !page.$('#noHood').hidden);
  page.set('#hoodq', '');
  check('clearing it brings them back', shown().length === 3 && page.$('#noHood').hidden, shown());

  page.set('#q', 'cafe');
  await b.until('search finds "Café" typed as "cafe"', () => results(page).join() === 'Café Ardent');
  check('with where, what and the sites\' own figures', /West Village · Japanese/.test(page.text('#qres')) && /Grade A.*4\.6★.*One Michelin star/.test(page.text('#qres')), page.text('#qres'));
  page.set('#q', 'dune');
  await b.until('a closed restaurant says so', () => results(page).join() === 'Dune' && /Closed/.test(page.text('#qres')));
  page.set('#q', 'ember');
  await b.until('one with no page here links to its own site', () => page.$('#qres a')?.href === 'https://kejjeh.github.io/omakase/omakase/');
  page.set('#q', 'west village');
  await b.until('a neighborhood comes before its restaurants', () => results(page)[0] === 'West Village' && results(page).includes('Café Ardent'));
  page.set('#q', 'zzz');
  await b.until('no match says so', () => /Nothing by that name/.test(page.text('#qres')));
  page.set('#q', 'bram');
  await b.until('an apostrophe does not get in the way', () => results(page).join() === "Bram's & Co");
  page.key('#q', 'Enter');
  check('Enter opens the first result', page.wentTo === `${BASE}p/?k=${ID.bram.slice(-9, -1)}`, page.wentTo);
  b.quiet('front page');

  page = await b.open(`${BASE}#place=${ID.ardent}`);
  await b.until("another site's link goes on to the neighborhood", () => page.wentTo === `${BASE}n/west-village/#place=${ID.ardent}`);
  page = await b.open(`${BASE}#place=nobody-knows-this`);
  await settle();
  check('an unknown one stays on the front page', page.wentTo === null, page.wentTo);
  b.quiet('links from other sites');
  b.close();
}

async function restaurantPage() {
  report.title('Read a restaurant page');
  const b = browser(join(built, 'docs'));
  let page = await b.open(`${BASE}p/?id=${ID.ardent}`);
  await b.until('it opens on that restaurant', () => page.text('#pname') === 'Café Ardent');
  same('each site\'s headline figure, side by side', page.$$('.chips li').map((li) => page.text(li)), EXPECTED.chips);
  same('one block per site that knows it', page.$$('.block h2').map((h) => h.firstChild.textContent.trim()), EXPECTED.blocks);
  const all = page.text('#place');
  for (const [name, words] of [
    ['its rating, reviews and price', /4\.6★ on Google from 1,200 reviews.*NYC Eats score4\.50.*Price\$\$\$/],
    ['its grade date', /Grade A.*GradedMay 19, 2026/],
    ['its latest award once', /One Michelin star \(2025\).*Honors2, 2024–2025.*Michelin · 1 star · 2025(?!.*1 star · 2024)/],
    ['a season that is over is said to be over', /Took part in Summer 2026 Restaurant Week \(\$60 dinner\)\. That season ended Sep 6, 2026\./],
    ['and who does not list it', /Not on NYC Deals\./],
  ]) check(name, words.test(all), all);
  check('an unsafe website address is not a link', !page.$$('a').some((a) => a.protocol === 'javascript:'));
  await b.until('the map has its pin', () => page.$$('#map .leaflet-overlay-pane path').length === 1);
  page.click('#psub a');
  await b.until('its neighborhood is a click away', () => page.wentTo === `${BASE}n/west-village/#place=${ID.ardent}`);
  b.quiet('restaurant page');

  page = await b.open(`${BASE}p/?id=${ID.cedar}`);
  await b.until('a set menu reads right', () => /Lunch \$30, 2 courses.*DaysMon–Wed.*checked Dec 1, 2026/.test(page.text('#place')));
  check('and links its proof', page.$$('a').some((a) => a.href === 'https://cedar.example/menu'));
  page = await b.open(`${BASE}p/?id=${ID.bram}`);
  await b.until('a happy hour reads right', () => /Mon–Fri, until 7 PM ?Where: bar only/.test(page.text('#place')));
  b.quiet('names and notes from outside');

  page = await b.open(`${BASE}p/?id=nobody-knows-this`);
  await b.until('an unknown restaurant says so', () => /None of the sites lists/.test(page.text('#pmsg')));
  page = await b.open(`${BASE}p/`);
  await b.until('so does an address with none', () => /No restaurant chosen/.test(page.text('#pmsg')));
  b.answer = async () => new Response('down', { status: 503 });
  page = await b.open(`${BASE}p/?id=${ID.bram}`);
  await b.until('and one that will not load', () => /could not be loaded/.test(page.text('#pmsg')));
  b.quiet('missing restaurants');
  b.close();
}

async function neighborhoodPage() {
  report.title('Read a neighborhood page');
  const b = browser(join(built, 'docs'));
  let page = await b.open(`${BASE}n/greenpoint/#place=${ID.bram}`);
  same('one section per site, in order', page.$$('section.site h2').map((h) => page.text(h)), EXPECTED.greenpoint);
  const hits = page.$$('li.hit');
  check('the linked restaurant is marked in each and scrolled to', hits.length === 3 && page.window.scrolledTo === hits[0], hits.length);
  same("its row carries the other sites' badges", page.text('#eats .family'), EXPECTED.bramElsewhere);
  same('no link leads nowhere', b.deadLinks(), []);
  b.quiet('Greenpoint');
  page = await b.open(`${BASE}n/belmont/`);
  check('a long list shows its best 15 and links to the rest', page.$$('#eats li').length === 15 && page.text('#eats .name') === 'Filler 16' && /Showing 15 of 16/.test(page.text('#eats .more')), page.text('#eats').slice(0, 200));
  b.quiet('Belmont');
  b.close();
}

async function committedPages() {
  report.title('Open the committed pages');
  const docs = join(ROOT, 'docs');
  const b = browser(docs);
  let page = await b.open(BASE);
  const hoods = page.$$('.boro li a');
  same(`all ${hoods.length} neighborhood links lead somewhere`, b.deadLinks(), []);
  b.quiet('front page');
  page = await b.open(hoods[Math.floor(hoods.length / 2)].href);
  check('a neighborhood page has restaurants on it', page.$$('section.site li').length > 0);
  b.quiet('neighborhood');
  const { names, ids } = JSON.parse(readFileSync(join(docs, 'search.json'), 'utf8'));
  const keyed = names.map((name, i) => [name, ids.slice(i * 8, i * 8 + 8)]).filter((r) => r[1].trim());
  const sample = Array.from({ length: 7 }, (_, i) => keyed[Math.floor((i * (keyed.length - 1)) / 6)]);
  // One from a file whose name starts with 0: the page and the build must spell it the same way.
  const early = Object.keys(JSON.parse(readFileSync(join(docs, 'p', 'd', '07.json'), 'utf8'))).map((id) => id.slice(-9, -1));
  sample.push(keyed.find((r) => early.includes(r[1])));
  let good = 0;
  for (const [name, key] of sample) {
    page = await b.open(`${BASE}p/?k=${key}`);
    for (let i = 0; i < 200 && page.text('#pname') === 'Restaurant'; i += 1) await new Promise((r) => setTimeout(r, 10));
    const bad = b.bad();
    if (page.$('#pname').textContent === name && page.$$('.block').length && !bad.length) good += 1;
    else check(`${name} opens cleanly`, false, bad.join(' | ') || page.text('#place'));
  }
  check(`${sample.length} restaurants from the search index (${keyed.length} in all) open their pages`, good === sample.length, good);
  b.close();
}
