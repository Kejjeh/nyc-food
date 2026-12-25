// The files the other sites would publish, invented for verify.mjs: a handful of
// made-up restaurants. Only the coordinates are real, so neighborhoods can be checked.
//
// EXPECTED is worked out by hand from the rows here and the rules in docs/adr/.
// If you change a row, redo its answer. Never paste in what the page printed.
import { HOSTILE } from './rig.mjs';

export const NOW = new Date('2026-12-10T17:00:00Z');

const FAMILY = 'https://kejjeh.github.io/';
const WEST_VILLAGE = { lat: 40.7337, lng: -74.0041 };
const GREENPOINT = { lat: 40.7290, lng: -73.9540 };
const BELMONT = { lat: 40.8546, lng: -73.8885 };   // Arthur Avenue, the Bronx
export const ID = { ardent: 'made-up-ardent', bram: 'made-up-bram', cedar: 'made-up-cedar', dune: 'made-up-dune' };
const place = (path) => `${FAMILY}${path}#place={place_id}`;

// Sixteen more in Belmont, scores 4.01 to 4.16: a page shows the best 15 and links to the rest.
const FILLER = Array.from({ length: 16 }, (_, i) => ({ id: `made-up-filler-${i + 1}-end`, name: `Filler ${i + 1}`, score: 4.01 + i / 100, rating: 4.2, neighborhood: 'Little Italy', ...BELMONT }));

/** path under <repo>/docs/ -> what that site published */
export const PUBLISHED = {
  'nyc-deals/docs/links.json': {
    generated_at: '2026-12-09T00:00:00+00:00',
    sites: {
      eats: { name: 'NYC Eats', url: place('nyc-eats/') }, roster: { name: 'NYC award roster', url: place('nyc-restaurants/') },
      omakase: { name: 'Omakase list', url: place('omakase/omakase/') }, pizza: { name: 'Pizza list', url: place('omakase/pizza/') },
      deal: { name: 'NYC Deals', url: place('nyc-deals/') }, happy_hour: { name: 'NYC Deals happy hours', url: place('nyc-deals/') },
    },
    places: {
      [ID.ardent]: { eats: 'NYC Eats score 4.50', roster: 'One Michelin star', omakase: 'Omakase list #2 of 3' },
      [ID.bram]: { eats: 'NYC Eats score 4.30', pizza: 'Pizza list #1 of 2', happy_hour: 'Happy hour from $5' },
    },
  },
  'nyc-deals/docs/data.json': {
    generated_at: '2026-12-09T00:00:00+00:00',
    // No coordinates anywhere: placed by the neighborhood name nyc-deals published.
    deals: [{ restaurant: `Cedar ${HOSTILE}`, place_id: ID.cedar, neighborhood: 'Greenpoint', borough: 'Brooklyn', address: '3 Example St', meal: 'lunch', days: ['mon', 'tue', 'wed'], deal_price: 30, courses: 2, notes: `Ask ${HOSTILE}`, proof_url: 'https://cedar.example/menu', checked_on: '2026-12-01' }],
    happy_hours: [{ restaurant: "Bram's & Co", place_id: ID.bram, days: ['mon', 'tue', 'wed', 'thu', 'fri'], start: null, end: '19:00', where: 'bar only', cheapest: 5, offers: [{ item: `Beer ${HOSTILE}`, price: 5, kind: 'drink' }], proof_url: 'https://bram.example/hh', checked_on: '2026-12-07', ...GREENPOINT }],
  },
  'nyc-eats/docs/data/restaurants.json': { meta: { generated_at: '2026-11-10T00:00:00Z' }, restaurants: [
    { id: ID.bram, name: "Bram's & Co", score: 4.3, rating: 4.4, reviews: 310, cuisine: 'Pizza', address: '2 Example St', neighborhood: 'Greenpoint', ...GREENPOINT },
    { id: ID.ardent, name: 'Café Ardent', score: 4.5, rating: 4.6, reviews: 1200, price: 3, cuisine: 'Japanese', address: '1 Example St', neighborhood: 'West Village', website: 'javascript:alert(1)', ...WEST_VILLAGE },
    ...FILLER,
  ] },
  'nyc-restaurants/docs/data/venues.json': { generated_at: '2026-12-06T00:00:00+00:00', season_label: 'Summer 2026', program_end: '2026-09-06', venues: [
    { name: 'Café Ardent', place_id: ID.ardent, status: 'open', prestige: 84, top_honor_label: 'One Michelin star', top_honor_year: 2025, award_count: 2, first_award_year: 2024, last_award_year: 2025,
      recognition: [{ source: 'michelin', level: '1 star', year: 2024 }, { source: 'michelin', level: '1 star', year: 2025 }],
      rw: { price_tiers: ['$60'], meal_periods: ['dinner'] }, ...WEST_VILLAGE },
    { name: 'Dune', place_id: ID.dune, status: 'closed', prestige: 99, top_honor_label: 'Bib Gourmand', ...BELMONT },
    { name: 'Nowhere', place_id: null, status: 'open', prestige: 50, top_honor_label: 'Bib Gourmand', lat: null, lng: null },
  ] },
  'omakase/docs/omakase/data.json': [
    { name: 'Topmost', composite_rating: 4.9, closed: true, google_trusted: true, place_id: null, nta_code: 'MN0203' },
    { name: 'Café Ardent', composite_rating: 4.5, google_trusted: true, place_id: ID.ardent, nta_code: 'MN0203', sources: 'G+Y' },
    // Its Google match is not trusted: it is searchable, but has no page here.
    { name: 'Ember Counter', composite_rating: 4.0, google_trusted: false, place_id: ID.bram, nta_code: 'MN0203' },
  ],
  'omakase/docs/pizza/data.json': [
    { name: 'Zed', composite_rating: 4.0, closed: true, google_trusted: false, nta_code: 'BK0101' },
    { name: "Bram's & Co", composite_rating: 4.4, google_trusted: true, place_id: ID.bram, nta_code: 'BK0101' },
  ],
  'nyc-health-grades/docs/grades.json': { site: { name: 'NYC health grades', url: place('nyc-health-grades/') }, places: { [ID.ardent]: { label: 'Health grade A', grade: 'A' } } },
  'nyc-health-grades/docs/data/places.json': { places: [{ place_id: ID.ardent, name: 'CAFE ARDENT', grade: 'A', grade_date: '2026-05-19', last_inspected: '2026-05-19' }] },
};

export const EXPECTED = {
  // Closed and unplaceable rows are left out; Topmost's closing leaves Ardent at #2 of 3.
  // Manhattan, then Brooklyn, then the Bronx.
  summaries: {
    'West Village': '1 award, 2 ranked, 1 on NYC Eats',
    Greenpoint: '1 deal, 1 happy hour, 1 ranked, 1 on NYC Eats',
    Belmont: '16 on NYC Eats',
  },
  placed: '19 restaurants placed',     // Ardent, Bram, Cedar and 16 fillers
  chips: ['Health grade A', 'Google 4.6★', '#2 of 3 · Omakase list', 'One Michelin star', 'Restaurant Week Summer 2026'],
  blocks: ['Health grade', 'Ratings and facts', 'Cuisine rankings', 'Awards', 'Restaurant Week'],
  greenpoint: ['Set-menu deals 1', 'Happy hours 1', 'Pizza list 1', 'Best rated on NYC Eats 1'],
  bramElsewhere: 'Elsewhere: Pizza list #1 of 2 · Happy hour from $5',      // on its NYC Eats row: every site but that one
};
