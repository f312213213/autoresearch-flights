"""
strategy.py — The agent's experiment file. MODIFY THIS each iteration.

Define which queries to run next. The explore.py script imports generate_queries()
and runs them through search.py.
"""

from __future__ import annotations

from datetime import date, timedelta


def generate_queries() -> list[dict]:
    """
    Generate the next batch of flight queries to explore.

    The agent should modify this function each iteration to explore
    different parts of the search space.

    Returns a list of query dicts with keys:
        type: "one-way" or "round-trip"
        origin: IATA code
        destination: IATA code
        departure_date: "YYYY-MM-DD" (for one-way) or same key for round-trip
        return_date: "YYYY-MM-DD" (round-trip only)
        seat_class: "economy" (default)
        max_stops: int or None
    """
    queries = []

    # === ITERATION 1: Weekly date sweep for PRG→TPE round trips ===
    # Sample every 7 days across May-July 2026, with 14-day trips
    base_depart = date(2026, 5, 1)
    trip_length = timedelta(days=14)

    for week_offset in range(0, 13):  # ~3 months of weekly samples
        depart = base_depart + timedelta(weeks=week_offset)
        ret = depart + trip_length
        queries.append(
            {
                "type": "round-trip",
                "origin": "PRG",
                "destination": "TPE",
                "departure_date": depart.isoformat(),
                "return_date": ret.isoformat(),
                "max_stops": 2,
            }
        )

    return queries
