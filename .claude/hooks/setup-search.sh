#!/bin/bash
# Hook: copy runtime templates before search-flights skill runs
# Copies strategy_template.py -> strategy.py if strategy.py doesn't exist
# Creates empty leaderboard.csv with headers if it doesn't exist

cd "$CLAUDE_PROJECT_DIR" || exit 0

if [ ! -f strategy.py ] && [ -f strategy_template.py ]; then
    cp strategy_template.py strategy.py
fi

if [ ! -f leaderboard.csv ]; then
    echo "timestamp,type,origin,destination,departure_date,return_date,segments,price_usd,duration_minutes,stops,airlines,score,error" > leaderboard.csv
fi
