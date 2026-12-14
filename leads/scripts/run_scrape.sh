#!/usr/bin/env bash
# Usage: leads/scripts/run_scrape.sh [queries-file] [-depth N]
# Scrapes Google Maps (needs outbound access to google.com), then splits the
# results into UK-compliant lists. Output lands in leads/out/ (gitignored).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
Q="${1:-$ROOT/leads/queries/uk-tradespeople-batch1.txt}"
DEPTH="${2:-2}"
RAW="$ROOT/leads/out/raw-$(date +%Y%m%d-%H%M).csv"
# FAST=1 uses plain HTTP (no browser download), and routes via $HTTPS_PROXY when set
# (needed in sandboxed sessions). -email reads addresses from each business's own site.
EXTRA=()
if [ "${FAST:-0}" = "1" ]; then
  EXTRA+=(-fast-mode -geo "${GEO:-53.4808,-2.2426}" -radius "${RADIUS:-10000}")
  [ -n "${HTTPS_PROXY:-}" ] && EXTRA+=(-proxies "$HTTPS_PROXY")
fi
DISABLE_TELEMETRY=1 "$ROOT/tools/bin/gmaps" -input "$Q" -results "$RAW" -depth "$DEPTH" -email \
  -exit-on-inactivity 3m "${EXTRA[@]}"
python3 -I "$ROOT/leads/scripts/enrich_emails.py" "$RAW"
python3 -I "$ROOT/leads/scripts/split_leads.py" "$RAW"
