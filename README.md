# autoresearch-flights

Autonomous flight price optimizer inspired by [Karpathy's autoresearch](https://github.com/karpathy/autoresearch) pattern. An AI agent systematically explores dates, routes, layover cities, and booking strategies to find the cheapest flights — using a reverse-engineered Google Flights API via [`gflights`](https://github.com/f312213213/gflights).

## Install

### Via skills CLI (recommended)

```bash
npx skills add f312213213/autoresearch-flights
```

### Manual install

```bash
# 1. Install gflights CLI (required dependency)
brew tap f312213213/gflights https://github.com/f312213213/gflights
brew install gflights

# 2. Install the skill globally
cp -r skills/search-flights ~/.claude/skills/

# 3. (Optional) Clone the full project for the autoresearch loop
git clone https://github.com/f312213213/autoresearch-flights.git
cd autoresearch-flights && uv sync
```

## Usage

Just describe what you want in natural language — Mandarin or English:

```
/search-flights Find cheapest TPE to PRG round-trip in early May, 50-day trip, layovers OK

/search-flights EVA Air ex-origin 4-segment ticket, middle legs Milan in Munich out, flexible origin

/search-flights PRG to TPE round-trip in June, 2 weeks, economy

/search-flights Tokyo nonstop round-trip from Taipei, 1 week, summer
```

The agent interprets your request, designs a search strategy, and runs 3-8 iterations exploring different combinations. It reports back in the same language you used.

### What it understands

| Concept | Examples |
|---------|---------|
| Round-trip | round-trip, RT |
| One-way | one-way, OW |
| Multi-city | multi-city, multi-segment |
| Ex-origin ticket | Book from a cheaper foreign origin (BKK, HKG, SIN...) to get lower fares |
| Open-jaw | Fly into city A, out of city B |
| Nonstop | nonstop, direct |
| Airline preference | EVA=BR, China Airlines=CI, STARLUX=JX, Cathay=CX, etc. |
| Flexible dates | early May, mid June, late July, summer, winter break |

The skill also understands Mandarin terms natively (e.g., it knows that a request for a particular type of ticket from a particular airline means a specific booking strategy).

### Example: Ex-origin ticket

A common Asia booking strategy — book from a cheap origin like Bangkok:

```
BKK -> PRG (positioning, Apr 28)
PRG -> MXP (your actual trip, May 1)
MUC -> BKK (return, Jun 20)
```

This 4-segment multi-city ticket on EVA Air can be significantly cheaper than booking PRG->MXP directly. The agent will try multiple ex-origins (BKK, HKG, SIN, KUL, NRT, ICN, MNL) and find the cheapest one.

## How it works

The agent runs in a loop:

```
Interpret request -> write search strategy -> query Google Flights -> log results -> repeat
```

Each iteration explores a different dimension of the search space (date sweep, layover cities, ex-origins, open-jaw, etc.) and appends results to a leaderboard.

## Project structure

```
.claude/skills/search-flights/
  SKILL.md        -- The Claude Code skill (natural language -> search)
  install.sh      -- One-liner installer
program.md        -- Default constraints and strategy space
search.py         -- Google Flights API client via gflights CLI (do not modify)
strategy.py       -- Current search strategy (agent modifies this)
explore.py        -- Runner script (executes strategy, logs results)
leaderboard.csv   -- Append-only results log (created on first run)
```

## Manual usage

```python
from search import query_round_trip, query_multi_city

# Round-trip
r = query_round_trip("PRG", "TPE", "2026-06-15", "2026-06-29", max_stops=2)
print(f"${r.price_usd} via {r.airlines}")

# Multi-city (ex-origin ticket pattern)
r = query_multi_city([
    {"origin": "BKK", "destination": "PRG", "date": "2026-04-28"},
    {"origin": "PRG", "destination": "MXP", "date": "2026-05-01"},
    {"origin": "MUC", "destination": "BKK", "date": "2026-06-20"},
], airlines=["BR"])
print(f"${r.price_usd} via {r.airlines}")
```

```bash
# Or run the current strategy directly
uv run python explore.py
```
