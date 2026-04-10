"""
search.py — Google Flights client via gflights CLI.
DO NOT MODIFY during agent loop.

Shells out to `gflights` (https://github.com/f312213213/gflights) which handles
the reverse-engineered Google Flights API, TLS fingerprinting, and response parsing.
"""

from __future__ import annotations

import json
import random
import subprocess
import time
from dataclasses import dataclass, field


@dataclass
class FlightLeg:
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    airline: str
    flight_number: str
    airline_name: str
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
    segments: list[str] = field(default_factory=list)  # multi-city: ["PRG→BKK", "BKK→TPE"]
    error: str | None = None


MAX_RETRIES = 3


def _human_delay(query_index: int, batch_size: int) -> None:
    """Sleep like a human browsing Google Flights.

    - Base delay: 2-5 seconds (random, not uniform)
    - Longer pauses every 4-6 queries (like a human thinking)
    - Gradually slower as the batch goes on (fatigue)
    """
    base = random.uniform(2.0, 5.0)

    # Every few queries, take a longer "thinking" pause
    if query_index > 0 and query_index % random.randint(4, 6) == 0:
        base += random.uniform(3.0, 8.0)

    # Slight fatigue: later queries are a bit slower
    fatigue = (query_index / max(batch_size, 1)) * random.uniform(0.5, 2.0)

    time.sleep(base + fatigue)


def _run_gflights(args: list[str]) -> dict:
    """Run gflights CLI and return parsed JSON. Retries on 429 with backoff."""
    cmd = ["gflights", *args, "--json"]

    # Log the query
    readable_args = " ".join(a for a in args if not a.startswith("--") and a not in ("economy", "premium_economy", "business", "first"))
    filter_args = [a for a in args if a.startswith("--")]
    ts = time.strftime("%H:%M:%S")
    print(f"  [{ts}] {readable_args}", end="")
    if filter_args:
        print(f"  ({' '.join(filter_args)})", end="")

    for attempt in range(MAX_RETRIES):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            print(f"  -> ERROR: {result.stderr.strip()[:80]}")
            raise RuntimeError(result.stderr.strip() or f"gflights exited with {result.returncode}")

        data = json.loads(result.stdout)

        # Check for rate limit in the response
        error = data.get("error", "") or ""
        if "429" in error or "Too Many Requests" in error:
            if attempt < MAX_RETRIES - 1:
                backoff = (2 ** attempt) * random.uniform(10.0, 20.0)
                print(f"  -> 429 rate limited, retrying in {backoff:.0f}s ({attempt + 2}/{MAX_RETRIES})")
                time.sleep(backoff)
                print(f"  [{time.strftime('%H:%M:%S')}] retry {readable_args}", end="")
                continue
            else:
                print(f"  -> 429 rate limited, giving up")
                return data

        # Log result
        price = data.get("priceUsd")
        if price is not None:
            airlines = ",".join(data.get("airlines", []))
            stops = data.get("stops", "?")
            dur = data.get("durationMinutes")
            dur_str = f"{dur // 60}h{dur % 60:02d}m" if dur else "?"
            print(f"  -> ${price} | {airlines} | {stops} stop | {dur_str}")
        else:
            print(f"  -> no results{' (' + error + ')' if error else ''}")

        return data

    return data  # Should not reach here


def _parse_legs(data: dict) -> list[FlightLeg]:
    """Parse leg data from gflights JSON."""
    return [
        FlightLeg(
            origin=leg["origin"],
            destination=leg["destination"],
            departure_time=leg.get("departureTime", ""),
            arrival_time=leg.get("arrivalTime", ""),
            duration_minutes=leg.get("durationMinutes", 0),
            airline=leg.get("airline", ""),
            flight_number=leg.get("flightNumber", ""),
            airline_name=leg.get("airlineName", ""),
            aircraft=leg.get("aircraft", ""),
        )
        for leg in data.get("legs", [])
    ]


def _build_filter_args(
    seat_class: str = "economy",
    adults: int = 1,
    max_stops: int | None = None,
    airlines: list[str] | None = None,
    max_duration: int | None = None,
    depart_time: str | None = None,
    arrive_time: str | None = None,
    layover_airports: list[str] | None = None,
    max_layover: int | None = None,
    max_price: int | None = None,
    checked_bags: int | None = None,
    carry_on: bool = False,
    no_basic_economy: bool = False,
    less_emissions: bool = False,
) -> list[str]:
    """Build common filter args for gflights CLI."""
    args = ["--class", seat_class, "--adults", str(adults)]
    if max_stops is not None:
        args += ["--stops", str(max_stops)]
    if airlines:
        args += ["--airlines", ",".join(airlines)]
    if max_duration is not None:
        args += ["--max-duration", str(max_duration)]
    if depart_time:
        args += ["--depart", depart_time]
    if arrive_time:
        args += ["--arrive", arrive_time]
    if layover_airports:
        args += ["--layover-airports", ",".join(layover_airports)]
    if max_layover is not None:
        args += ["--max-layover", str(max_layover)]
    if max_price is not None:
        args += ["--max-price", str(max_price)]
    if checked_bags is not None:
        args += ["--checked-bags", str(checked_bags)]
    if carry_on:
        args += ["--carry-on"]
    if no_basic_economy:
        args += ["--no-basic-economy"]
    if less_emissions:
        args += ["--less-emissions"]
    return args


def _error_result(origin: str, destination: str, departure_date: str, return_date: str | None, error: str) -> FlightResult:
    return FlightResult(
        origin=origin, destination=destination,
        departure_date=departure_date, return_date=return_date,
        price_usd=None, duration_minutes=None, stops=None,
        error=error,
    )


def query_one_way(origin: str, destination: str, date: str, **filters) -> FlightResult:
    """Query a single one-way flight."""
    args = [origin, destination, date] + _build_filter_args(**filters)
    try:
        data = _run_gflights(args)
    except Exception as e:
        return _error_result(origin, destination, date, None, str(e))

    return FlightResult(
        origin=origin, destination=destination,
        departure_date=date, return_date=None,
        price_usd=data.get("priceUsd"),
        duration_minutes=data.get("durationMinutes"),
        stops=data.get("stops"),
        airlines=data.get("airlines", []),
        legs=_parse_legs(data),
    )


def query_round_trip(origin: str, destination: str, departure_date: str, return_date: str, **filters) -> FlightResult:
    """Query a round-trip flight."""
    args = [origin, destination, departure_date, return_date] + _build_filter_args(**filters)
    try:
        data = _run_gflights(args)
    except Exception as e:
        return _error_result(origin, destination, departure_date, return_date, str(e))

    return FlightResult(
        origin=origin, destination=destination,
        departure_date=departure_date, return_date=return_date,
        price_usd=data.get("priceUsd"),
        duration_minutes=data.get("durationMinutes"),
        stops=data.get("stops"),
        airlines=data.get("airlines", []),
        legs=_parse_legs(data),
    )


def query_multi_city(segments: list[dict], **filters) -> FlightResult:
    """Query a multi-city itinerary.

    Args:
        segments: List of dicts with keys: origin, destination, date
                  e.g. [{"origin": "PRG", "destination": "BKK", "date": "2026-06-15"},
                        {"origin": "BKK", "destination": "TPE", "date": "2026-06-20"}]
        **filters: Common filter args (seat_class, adults, max_stops, etc.)
    """
    args = ["--multi"]
    for seg in segments:
        args += [seg["origin"], seg["destination"], seg["date"]]
    args += _build_filter_args(**filters)

    seg_labels = [f"{s['origin']}→{s['destination']}" for s in segments]
    origin = segments[0]["origin"]
    destination = segments[-1]["destination"]
    departure_date = segments[0]["date"]

    try:
        data = _run_gflights(args)
    except Exception as e:
        return _error_result(origin, destination, departure_date, None, str(e))

    return FlightResult(
        origin=origin, destination=destination,
        departure_date=departure_date, return_date=None,
        price_usd=data.get("priceUsd"),
        duration_minutes=data.get("durationMinutes"),
        stops=data.get("stops"),
        airlines=data.get("airlines", []),
        legs=_parse_legs(data),
        segments=seg_labels,
    )


def query_batch(queries: list[dict]) -> list[FlightResult]:
    """Run a batch of queries with human-like delays between each.

    Each query dict should have a 'type' key: 'one-way', 'round-trip', or 'multi-city'.
    For multi-city, pass 'segments' instead of origin/destination/date.
    All other keys are passed as filter args.
    """
    results = []
    batch_size = len(queries)
    for i, q in enumerate(queries):
        q = q.copy()
        trip_type = q.pop("type", "round-trip")
        try:
            if trip_type == "one-way":
                r = query_one_way(**q)
            elif trip_type == "multi-city":
                r = query_multi_city(**q)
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
        if i < batch_size - 1:
            _human_delay(i, batch_size)
    return results
