#!/usr/bin/env bash
# Run the gosom Google Maps scraper in Docker.
# Usage: scraper/run.sh [queries file] [depth]
#   scraper/run.sh                                  # sample: 2 queries, depth 1
#   scraper/run.sh scraper/queries-uk-trades.txt 3  # full UK list
set -euo pipefail

cd "$(dirname "$0")/.."
QUERIES="${1:-scraper/queries-sample.txt}"
DEPTH="${2:-1}"
mkdir -p output
STAMP="$(date +%Y%m%d-%H%M)"
OUT="results-${STAMP}.csv"

docker run --rm \
  -v gmaps-playwright-cache:/opt \
  -v "$PWD/${QUERIES}:/queries.txt:ro" \
  -v "$PWD/output:/out" \
  gosom/google-maps-scraper \
  -input /queries.txt \
  -results "/out/${OUT}" \
  -lang en \
  -depth "${DEPTH}" \
  -email \
  -c 2 \
  -exit-on-inactivity 3m

echo "Done: output/${OUT}"
echo "Next: python3 tools/prepare_leads.py review output/${OUT}"
