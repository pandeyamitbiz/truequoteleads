#!/usr/bin/env bash
# Usage: leads/scripts/run_scrape.sh [queries-file] [-depth N]
# Scrapes Google Maps (needs outbound access to google.com), then splits the
# results into UK-compliant lists. Output lands in leads/out/ (gitignored).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
Q="${1:-$ROOT/leads/queries/uk-tradespeople-batch1.txt}"
DEPTH="${2:-2}"
RAW="$ROOT/leads/out/raw-$(date +%Y%m%d-%H%M).csv"
# -email: pull published addresses from each business's own website.
# -lang en-GB / -geo are left to the query text ("... in Leeds, UK").
"$ROOT/tools/bin/gmaps" -input "$Q" -results "$RAW" -depth "$DEPTH" -email \
  -lang en -exit-on-inactivity 3m
python3 -I "$ROOT/leads/scripts/split_leads.py" "$RAW"
