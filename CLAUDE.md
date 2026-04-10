# AutoResearch Flights

Autonomous flight price optimizer using the autoresearch pattern (inspired by Karpathy).

## Quick start

Run `/search-flights` to start the autonomous search loop.

## How it works

1. `program.md` — Agent instructions: constraints, strategy space, loop rules
2. `search.py` — **IMMUTABLE** Google Flights client (wraps `gflights` CLI)
3. `strategy_template.py` — Template for strategy (committed to repo)
4. `strategy.py` — **MUTABLE** runtime copy. Agent modifies this each iteration (gitignored)
5. `explore.py` — Runner. Copies template to strategy.py if missing, executes it, appends to leaderboard.csv
6. `leaderboard.csv` — Append-only results log (gitignored)

## Agent loop

```
Read program.md → modify strategy.py → run `uv run python explore.py` → check leaderboard → commit → repeat
```

## Rules

- Never modify `search.py` or `explore.py` during the agent loop
- Only modify `strategy.py` — specifically `generate_queries()`
- `strategy.py` and `leaderboard.csv` are gitignored (runtime files, not committed)
- Rate limit: 1-2 second delay between API calls (handled by search.py)
