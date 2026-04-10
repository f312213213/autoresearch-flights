# AutoResearch Flights

Autonomous flight price optimizer using the autoresearch pattern (inspired by Karpathy).

## Quick start

Run `/search-flights` to start the autonomous search loop.

## How it works

1. `program.md` — Agent instructions: constraints, strategy space, loop rules
2. `search.py` — **IMMUTABLE** Google Flights client (wraps `gflights` CLI)
3. `strategy.py` — **MUTABLE** experiment file. Agent modifies this each iteration
4. `explore.py` — Runner. Executes strategy, appends to leaderboard.csv
5. `leaderboard.csv` — Append-only results log

## Agent loop

```
Read program.md → modify strategy.py → run `uv run python explore.py` → check leaderboard → commit → repeat
```

## Rules

- Never modify `search.py` or `explore.py` during the agent loop
- Only modify `strategy.py` — specifically `generate_queries()`
- Always append to leaderboard.csv, never truncate
- Commit after each iteration with reasoning in the commit message
- Rate limit: 1-2 second delay between API calls (handled by search.py)
