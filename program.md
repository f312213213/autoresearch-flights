# AutoResearch: Flight Price Optimization

## Goal
Find the cheapest flights for a given trip by systematically exploring the search space of dates, routes, layover cities, and booking strategies.

## Metric
**Primary**: Total price (USD), lower is better.
**Secondary**: Duration (hours). Use a weighted score when prices are within 10% of each other: `score = price + (duration_hours * 5)`.

## Constraints (edit these for your trip)
```yaml
origin: TPE          # IATA airport code
destination: PRG     # IATA airport code
earliest_depart: 2026-06-01
latest_return: 2026-09-30
min_trip_days: 7
max_trip_days: 21
max_stops: 2
seat_class: economy
passengers: 1
```

## Strategy Space
The agent should explore these dimensions, starting broad and zooming in:

1. **Date sweep** -- Sample departure dates weekly across the range. Find the cheapest week, then sweep daily within +/-3 days of the best.
2. **Layover cities** -- Try common Asia-connecting hubs: IST, DOH, DXB, BKK, SIN, HKG, ICN, NRT, KUL, AUH.
3. **Nearby airports** -- Try alternative airports near origin/destination.
4. **Multi-city / split ticketing** -- Use `query_multi_city` to price separate legs as a single booking. This often beats round-trip pricing for creative routing.
5. **Open jaw** -- Try arriving at one airport, departing from another nearby.
6. **Day-of-week patterns** -- Once data accumulates, identify cheapest departure days and exploit the pattern.
7. **Return date flexibility** -- For each good outbound, sweep return dates.
8. **Airline filtering** -- If a specific carrier is consistently cheap, filter by airline to find its best dates.
9. **Time-of-day filtering** -- Use `depart_time` / `arrive_time` to find off-peak departures that may be cheaper.

## Agent Loop
1. Read `leaderboard.csv` to see current best results.
2. Pick a search strategy (from the strategy space above) that hasn't been fully explored.
3. Modify `strategy.py` to encode the next batch of queries.
4. Run: `uv run python explore.py`
5. Check results -- new entries appear in `leaderboard.csv`.
6. Commit the updated leaderboard and strategy.
7. If the best price improved, log it. If not, try a different strategy dimension.
8. Repeat.

## Rules
- **DO NOT modify** `search.py` -- it's the stable flight query interface.
- **DO modify** `strategy.py` -- this is your experiment file.
- Each iteration should query a batch of ~10-20 flight combos (don't hammer the API).
- Always append to `leaderboard.csv`, never truncate it.
- Add a 1-2 second delay between API calls.
- Log your reasoning for each strategy choice in the git commit message.
