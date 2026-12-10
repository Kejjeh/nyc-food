"""Tiny published files, shaped like the real ones, with coordinates in known neighborhoods."""
WV = (40.7337, -74.0041)       # West Village (MN0203)
GP = (40.7290, -73.9540)       # Greenpoint (BK0101)
PID_A = "ChIJaaaaaaaaaaaaaaaaaaaa"
PID_B = "ChIJbbbbbbbbbbbbbbbbbbbb"
PID_C = "ChIJcccccccccccccccccccc"
O = "https://kejjeh.github.io/"


def inputs(**over):
    d = {
        "links": {
            "generated_at": "2026-12-06T00:00:00+00:00",
            "sites": {
                "eats": {"name": "NYC Eats", "url": O + "nyc-eats/#place={place_id}"},
                "roster": {"name": "NYC award roster", "url": O + "nyc-restaurants/#place={place_id}"},
                "omakase": {"name": "Omakase list", "url": O + "omakase/omakase/#place={place_id}"},
                "deal": {"name": "NYC Deals", "url": O + "nyc-deals/#place={place_id}"},
            },
            "places": {
                PID_A: {"eats": "NYC Eats score 4.50", "roster": "One Michelin star", "omakase": "Omakase list #2 of 3"},
                PID_B: {"eats": "NYC Eats score 4.30"},
            },
        },
        "eats": {"meta": {"generated_at": "2026-11-10T00:00:00Z"}, "restaurants": [
            {"id": PID_B, "name": "Bee", "lat": GP[0], "lng": GP[1], "score": 4.3, "neighborhood": "Greenpoint",
             "grade": {"letter": "A", "date": "2026-01-01"}, "cuisine": "Thai", "address": "1 B St"},
            {"id": PID_A, "name": "Ay", "lat": WV[0], "lng": WV[1], "score": 4.5, "neighborhood": "West Village",
             "grade": None, "cuisine": "Japanese", "address": "1 A St"},
        ]},
        "roster": {"generated_at": "2026-12-06T00:00:00+00:00", "season_label": "Summer 2026",
                   "program_end": "2026-09-06", "venues": [
            {"name": "Ay", "place_id": PID_A, "lat": WV[0], "lng": WV[1], "status": "open", "prestige": 84,
             "top_honor_label": "One Michelin star", "rw": {"price_tiers": ["$60"], "meal_periods": ["dinner"]},
             "recognition": [{"source": "michelin", "level": "1 star", "year": 2024},
                             {"source": "michelin", "level": "1 star", "year": 2025}]},
            {"name": "Gone", "place_id": None, "lat": WV[0], "lng": WV[1], "status": "closed", "prestige": 99,
             "top_honor_label": "Three Michelin stars"},
            {"name": "Nowhere", "place_id": None, "lat": None, "lng": None, "status": "open", "prestige": 50,
             "top_honor_label": "Bib Gourmand"},
        ]},
        "deals": {"generated_at": "2026-12-06T00:00:00+00:00", "deals": [
            {"restaurant": "Cee", "place_id": PID_C, "neighborhood": "Greenpoint", "meal": "lunch",
             "deal_price": 30, "address": "1 C St", "proof_url": "https://cee.example/menu"},
        ], "happy_hours": [
            {"restaurant": "Bee Bar", "place_id": PID_B, "lat": GP[0], "lng": GP[1], "days": ["mon", "tue"],
             "end": "19:00", "cheapest": 5, "offers": [{"item": "Beer", "price": 5, "kind": "drink"}],
             "proof_url": "https://bee.example/hh", "checked_on": "2026-12-07"},
        ]},
        "cuisines": {"omakase": {"name": "Omakase list", "rows": [
            {"name": "Top", "composite_rating": 4.9, "closed": True, "google_trusted": True, "place_id": None,
             "nta_code": "MN0203"},
            # Its own NTA code says Greenpoint, but its place_id's coordinates say West Village: coordinates win.
            {"name": "Ay", "composite_rating": 4.5, "google_trusted": True, "place_id": PID_A, "nta_code": "BK0101"},
            {"name": "Untrusted", "composite_rating": 4.0, "google_trusted": False, "place_id": PID_B,
             "nta_code": "MN0203"},
        ]}},
        "extras": {},
    }
    d.update(over)
    return d
