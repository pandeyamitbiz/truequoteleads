#!/usr/bin/env bash
# Fails loudly if Sellbird could send without human approval. Run before every `sellbird run`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
for f in "$ROOT/config/sellbird/sellbird.local.yaml" "$ROOT/tools/sellbird/sellbird.local.yaml"; do
  [ -f "$f" ] || continue
  grep -Eq '^\s+require_approval:\s*true\b' "$f" || { echo "FAIL: require_approval is not true in $f" >&2; exit 1; }
  grep -Eq '^\s+require_approval:\s*false' "$f" && { echo "FAIL: autopilot enabled in $f" >&2; exit 1; }
done
echo "OK: require_approval: true (outbox approval required for every email)"
