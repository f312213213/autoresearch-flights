"""
strategy.py -- The agent's experiment file. MODIFY THIS each iteration.

Define which queries to run next. The explore.py script imports generate_queries()
and runs them through search.py.
"""

from __future__ import annotations

from datetime import date, timedelta


def generate_queries() -> list[dict]:
    """
    Generate the next batch of flight queries to explore.

    The agent rewrites this function each iteration to explore
    different parts of the search space.

    Returns a list of query dicts with keys:
        type: "one-way", "round-trip", or "multi-city"
        origin: IATA code (for one-way / round-trip)
        destination: IATA code (for one-way / round-trip)
        date: "YYYY-MM-DD" (one-way)
        departure_date: "YYYY-MM-DD" (round-trip)
        return_date: "YYYY-MM-DD" (round-trip)
        segments: list of {origin, destination, date} dicts (multi-city)
        + any filter kwargs: seat_class, max_stops, airlines, etc.
    """
    queries = []

    # === Example: weekly date sweep for round-trip ===
    # Uncomment and edit for your search:
    #
    # base_depart = date(2026, 6, 1)
    # trip_length = timedelta(days=14)
    #
    # for week_offset in range(0, 8):
    #     depart = base_depart + timedelta(weeks=week_offset)
    #     ret = depart + trip_length
    #     queries.append({
    #         "type": "round-trip",
    #         "origin": "TPE",
    #         "destination": "PRG",
    #         "departure_date": depart.isoformat(),
    #         "return_date": ret.isoformat(),
    #         "max_stops": 2,
    #     })

    # === Example: multi-city / ex-origin ticket ===
    #
    # queries.append({
    #     "type": "multi-city",
    #     "segments": [
    #         {"origin": "BKK", "destination": "PRG", "date": "2026-06-01"},
    #         {"origin": "PRG", "destination": "MXP", "date": "2026-06-15"},
    #         {"origin": "MUC", "destination": "BKK", "date": "2026-07-01"},
    #     ],
    #     "airlines": ["BR"],
    # })

    return queries
