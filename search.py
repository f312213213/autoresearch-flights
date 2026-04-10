"""
search.py — Google Flights client via reverse-engineered POST API.
DO NOT MODIFY during agent loop.

Uses the GetShoppingResults RPC endpoint with JSON payload.
TLS fingerprint impersonation via curl_cffi to avoid bot detection.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from urllib.parse import quote

from curl_cffi import requests

ENDPOINT = (
    "https://www.google.com/_/FlightsFrontendUi/data/"
    "travel.frontend.flights.FlightsFrontendService/GetShoppingResults"
)

# Seat class mapping
SEAT_MAP = {"economy": 1, "premium_economy": 2, "business": 3, "first": 4}
# Trip type mapping
TRIP_MAP = {"round-trip": 1, "one-way": 2, "multi-city": 3}
# Stops mapping: None=any, 0=nonstop only not supported in filter, use 1=nonstop, 2=1stop, 3=2stops
STOPS_MAP = {0: 1, 1: 2, 2: 3, None: 0}


@dataclass
class FlightLeg:
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    airline: str
    flight_number: str
    aircraft: str


@dataclass
class FlightResult:
    origin: str
    destination: str
    departure_date: str
    return_date: str | None
    price_usd: float | None
    duration_minutes: int | None
    stops: int | None
    airlines: list[str] = field(default_factory=list)
    legs: list[FlightLeg] = field(default_factory=list)
    error: str | None = None


def _build_segment(origin: str, destination: str, date: str, max_stops: int | None = None) -> list:
    """Build a flight segment for the request payload."""
    stops_filter = STOPS_MAP.get(max_stops, 0)
    return [
        [[[origin, 0]]],       # [0] departure airports
        [[[destination, 0]]],  # [1] arrival airports
        None,                  # [2] time constraints
        stops_filter,          # [3] stops filter
        None,                  # [4] airline filter
        None,                  # [5] MUST be None not scalar
        date,                  # [6] travel date YYYY-MM-DD
        None,                  # [7] max duration
        None,                  # [8] selected flight
        None,                  # [9] layover airports
        None,                  # [10] MUST be None not scalar
        None,                  # [11]
        None,                  # [12] layover max duration
        None,                  # [13] emissions filter
        3,                     # [14] hardcoded
    ]


def _build_payload(
    segments: list[list],
    trip_type: str = "round-trip",
    seat_class: str = "economy",
    adults: int = 1,
    children: int = 0,
) -> str:
    """Build the f.req payload for GetShoppingResults."""
    filters = [
        [],  # outer[0]
        [
            None,                       # [0]
            None,                       # [1]
            TRIP_MAP[trip_type],        # [2] trip type
            None,                       # [3]
            [],                         # [4] MUST be [] not scalar
            SEAT_MAP[seat_class],       # [5] seat class
            [adults, children, 0, 0],   # [6] passengers
            None,                       # [7] max price
            None,                       # [8]
            None,                       # [9]
            None,                       # [10] bags
            None,                       # [11]
            None,                       # [12]
            segments,                   # [13] flight segments
            None,                       # [14]
            None,                       # [15]
            None,                       # [16]
            1,                          # [17] hardcoded
            None, None, None, None, None, None, None, None, None, None,  # [18-27]
            0,                          # [28] exclude basic economy
        ],
        2,  # sort by cheapest
        1,  # all results
        0,
        1,
    ]

    # Double-encode: inner filters as JSON string inside outer [null, "<json>"]
    filters_json = json.dumps(filters, separators=(",", ":"))
    outer = json.dumps([None, filters_json], separators=(",", ":"))
    return f"f.req={quote(outer)}"


def _parse_response(text: str) -> list[dict]:
    """Parse the GetShoppingResults response into flight dicts."""
    cleaned = text.lstrip(")]}'\\n\n ")
    try:
        raw = json.loads(cleaned)
    except json.JSONDecodeError:
        return []

    try:
        inner = json.loads(raw[0][2])
    except (IndexError, TypeError, json.JSONDecodeError):
        return []

    flights = []
    for block_idx in [2, 3]:
        try:
            block = inner[block_idx]
            if not block or not block[0]:
                continue
            for itinerary in block[0]:
                flight = _parse_itinerary(itinerary)
                if flight:
                    flights.append(flight)
        except (IndexError, TypeError):
            continue

    return flights


def _parse_itinerary(k: list) -> dict | None:
    """Parse a single itinerary from the response.

    Structure:
        k[0] = [carrier_code, [carrier_names], [[leg0], [leg1], ...], ...]
        k[1] = [[None, price_usd], booking_token]

    Leg fields:
        [3]=origin, [6]=dest, [8]=dep_time [h,m], [10]=arr_time [h,m],
        [11]=duration_min, [17]=aircraft, [20]=dep_date, [21]=arr_date,
        [22]=[airline_code, flight_num, ?, airline_name]
    """
    try:
        price = k[1][0][1]
    except (IndexError, TypeError):
        return None

    legs = []
    total_duration = 0

    try:
        for fl in k[0][2]:  # k[0][2] is the list of legs
            try:
                airline_info = fl[22] if len(fl) > 22 and fl[22] else []
                leg = {
                    "origin": fl[3] if len(fl) > 3 else "",
                    "destination": fl[6] if len(fl) > 6 else "",
                    "departure_time": fl[8] if len(fl) > 8 else [],
                    "arrival_time": fl[10] if len(fl) > 10 else [],
                    "duration_minutes": fl[11] if len(fl) > 11 else 0,
                    "aircraft": fl[17] if len(fl) > 17 else "",
                    "departure_date": fl[20] if len(fl) > 20 else [],
                    "arrival_date": fl[21] if len(fl) > 21 else [],
                    "airline": airline_info[0] if len(airline_info) > 0 else "",
                    "flight_number": airline_info[1] if len(airline_info) > 1 else "",
                    "airline_name": airline_info[3] if len(airline_info) > 3 else "",
                }
                legs.append(leg)
                total_duration += leg["duration_minutes"] or 0
            except (IndexError, TypeError):
                continue
    except (IndexError, TypeError):
        pass

    return {
        "price": price,
        "legs": legs,
        "total_duration": total_duration,
        "stops": max(0, len(legs) - 1),
    }


def _make_request(payload: str) -> str:
    """Send request with TLS fingerprint impersonation."""
    resp = requests.post(
        ENDPOINT,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
        impersonate="chrome",
    )
    resp.raise_for_status()
    return resp.text


def query_one_way(
    origin: str,
    destination: str,
    date: str,
    seat_class: str = "economy",
    adults: int = 1,
    max_stops: int | None = None,
) -> FlightResult:
    """Query a single one-way flight."""
    segment = _build_segment(origin, destination, date, max_stops)
    payload = _build_payload([segment], trip_type="one-way", seat_class=seat_class, adults=adults)

    try:
        text = _make_request(payload)
        flights = _parse_response(text)
    except Exception as e:
        return FlightResult(
            origin=origin, destination=destination,
            departure_date=date, return_date=None,
            price_usd=None, duration_minutes=None, stops=None,
            error=str(e),
        )

    if not flights:
        return FlightResult(
            origin=origin, destination=destination,
            departure_date=date, return_date=None,
            price_usd=None, duration_minutes=None, stops=None,
            error="NO_RESULTS",
        )

    best = min(flights, key=lambda f: f["price"])
    return FlightResult(
        origin=origin, destination=destination,
        departure_date=date, return_date=None,
        price_usd=best["price"],
        duration_minutes=best["total_duration"],
        stops=best["stops"],
        airlines=list({l["airline"] for l in best["legs"] if l["airline"]}),
    )


def query_round_trip(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    seat_class: str = "economy",
    adults: int = 1,
    max_stops: int | None = None,
) -> FlightResult:
    """Query a round-trip flight."""
    seg_out = _build_segment(origin, destination, departure_date, max_stops)
    seg_ret = _build_segment(destination, origin, return_date, max_stops)
    payload = _build_payload(
        [seg_out, seg_ret], trip_type="round-trip",
        seat_class=seat_class, adults=adults,
    )

    try:
        text = _make_request(payload)
        flights = _parse_response(text)
    except Exception as e:
        return FlightResult(
            origin=origin, destination=destination,
            departure_date=departure_date, return_date=return_date,
            price_usd=None, duration_minutes=None, stops=None,
            error=str(e),
        )

    if not flights:
        return FlightResult(
            origin=origin, destination=destination,
            departure_date=departure_date, return_date=return_date,
            price_usd=None, duration_minutes=None, stops=None,
            error="NO_RESULTS",
        )

    best = min(flights, key=lambda f: f["price"])
    return FlightResult(
        origin=origin, destination=destination,
        departure_date=departure_date, return_date=return_date,
        price_usd=best["price"],
        duration_minutes=best["total_duration"],
        stops=best["stops"],
        airlines=list({l["airline"] for l in best["legs"] if l["airline"]}),
    )


def query_batch(queries: list[dict], delay: float = 1.5) -> list[FlightResult]:
    """Run a batch of queries with delay between each."""
    results = []
    for i, q in enumerate(queries):
        q = q.copy()
        trip_type = q.pop("type", "round-trip")
        try:
            if trip_type == "one-way":
                r = query_one_way(**q)
            else:
                r = query_round_trip(**q)
            results.append(r)
        except Exception as e:
            results.append(FlightResult(
                origin=q.get("origin", "?"),
                destination=q.get("destination", "?"),
                departure_date=q.get("departure_date", q.get("date", "?")),
                return_date=q.get("return_date"),
                price_usd=None, duration_minutes=None, stops=None,
                error=str(e),
            ))
        if i < len(queries) - 1:
            time.sleep(delay)
    return results
