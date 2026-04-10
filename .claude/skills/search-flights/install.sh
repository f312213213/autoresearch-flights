#!/bin/bash
# Install search-flights skill for Claude Code
#
# Usage:
#   npx skills add f312213213/autoresearch-flights
#   -- or --
#   bash install.sh

set -e

echo "Installing search-flights skill..."

# Check gflights is installed
if ! command -v gflights &>/dev/null; then
    echo ""
    echo "gflights CLI not found. Installing via Homebrew..."
    if command -v brew &>/dev/null; then
        brew tap f312213213/gflights https://github.com/f312213213/gflights
        brew install gflights
    else
        echo "Error: Homebrew not found. Install gflights manually:"
        echo "  https://github.com/f312213213/gflights"
        exit 1
    fi
fi

echo ""
echo "Done! gflights CLI is ready."
echo ""
echo "To install the skill via the skills CLI:"
echo "  npx skills add f312213213/autoresearch-flights"
echo ""
echo "Or copy manually:"
echo "  cp -r skills/search-flights ~/.claude/skills/"
echo ""
echo "Usage in Claude Code:"
echo '  /search-flights Find TPE to PRG round-trip in June, 2 weeks'
echo '  /search-flights EVA Air ex-origin 4-segment ticket, Milan in Munich out'
echo ""
