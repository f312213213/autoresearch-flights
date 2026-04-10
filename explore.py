"""
explore.py — Runner script. Executes the current strategy and appends results to leaderboard.

Usage: uv run python explore.py
"""

from __future__ import annotations

import csv
import shutil
from datetime import datetime
from pathlib import Path

from search import query_batch

STRATEGY_FILE = Path("strategy.py")
STRATEGY_TEMPLATE = Path("strategy_template.py")


def ensure_strategy():
    """Copy strategy_template.py to strategy.py if it doesn't exist."""
    if not STRATEGY_FILE.exists():
        if STRATEGY_TEMPLATE.exists():
            shutil.copy(STRATEGY_TEMPLATE, STRATEGY_FILE)
            print(f"Created {STRATEGY_FILE} from template. Edit it to define your queries.")
        else:
            raise FileNotFoundError(
                "No strategy.py or strategy_template.py found. "
                "Create strategy.py with a generate_queries() function."
            )

LEADERBOARD = Path("leaderboard.csv")
FIELDNAMES = [
    "timestamp",
    "type",
    "origin",
    "destination",
    "departure_date",
    "return_date",
    "segments",
    "price_usd",
    "duration_minutes",
    "stops",
    "airlines",
    "score",
    "error",
]


def compute_score(price: float | None, duration_minutes: int | None) -> float | None:
    """Weighted score: price + (duration_hours * 5). Lower is better."""
    if price is None:
        return None
    duration_hours = (duration_minutes or 0) / 60
    return round(price + duration_hours * 5, 2)


def ensure_leaderboard():
    """Create leaderboard CSV with headers if it doesn't exist."""
    if not LEADERBOARD.exists():
        with open(LEADERBOARD, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()


def append_results(results):
    """Append flight results to leaderboard."""
    with open(LEADERBOARD, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        for r in results:
            trip_type = "multi-city" if r.segments else ("one-way" if not r.return_date else "round-trip")
            writer.writerow(
                {
                    "timestamp": datetime.now().isoformat(),
                    "type": trip_type,
                    "origin": r.origin,
                    "destination": r.destination,
                    "departure_date": r.departure_date,
                    "return_date": r.return_date or "",
                    "segments": " / ".join(r.segments) if r.segments else "",
                    "price_usd": r.price_usd or "",
                    "duration_minutes": r.duration_minutes or "",
                    "stops": r.stops if r.stops is not None else "",
                    "airlines": "|".join(r.airlines) if r.airlines else "",
                    "score": compute_score(r.price_usd, r.duration_minutes) or "",
                    "error": r.error or "",
                }
            )


def print_summary(results):
    """Print a summary of this iteration's results."""
    valid = [r for r in results if r.price_usd is not None]
    print(f"\n{'=' * 60}")
    print(f"Exploration complete: {len(results)} queries, {len(valid)} with results")

    if valid:
        best = min(valid, key=lambda r: r.price_usd)
        print(f"\nBest this batch:")
        route = " / ".join(best.segments) if best.segments else f"{best.origin} → {best.destination}"
        print(f"  {route}")
        print(f"  Depart: {best.departure_date}  Return: {best.return_date or 'one-way'}")
        print(f"  Price: ${best.price_usd:.0f}  Duration: {best.duration_minutes}min  Stops: {best.stops}")
        print(f"  Airlines: {best.airlines}")

    # Show overall best from leaderboard
    if LEADERBOARD.exists():
        with open(LEADERBOARD) as f:
            reader = csv.DictReader(f)
            all_rows = [r for r in reader if r["price_usd"]]
        if all_rows:
            overall_best = min(all_rows, key=lambda r: float(r["price_usd"]))
            print(f"\nOverall best (all time):")
            print(f"  {overall_best['origin']} → {overall_best['destination']}")
            print(f"  Depart: {overall_best['departure_date']}  Return: {overall_best['return_date'] or 'one-way'}")
            print(f"  Price: ${float(overall_best['price_usd']):.0f}")

    print(f"{'=' * 60}\n")


def main():
    ensure_strategy()
    ensure_leaderboard()

    from strategy import generate_queries  # noqa: E402 — deferred import, file may not exist at module load

    print("Generating queries from strategy.py...")
    queries = generate_queries()
    print(f"Running {len(queries)} queries...")

    results = query_batch(queries)

    append_results(results)
    print_summary(results)


if __name__ == "__main__":
    main()
