#!/usr/bin/env bash
# Clone and build both lead tools into tools/ (gitignored). Safe to re-run.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/tools"
mkdir -p bin

clone() { [ -d "$2/.git" ] && git -C "$2" pull --ff-only -q || git clone --depth 1 -q "$1" "$2"; }

echo "== gosom/google-maps-scraper =="
clone https://github.com/gosom/google-maps-scraper gmaps-scraper
# go.mod asks for a newer Go than some distros ship; GOTOOLCHAIN=auto fetches it.
(cd gmaps-scraper && GOTOOLCHAIN=auto go build -o "$ROOT/tools/bin/gmaps" .)
echo "built tools/bin/gmaps"

echo "== ethanplusai/sellbird =="
clone https://github.com/ethanplusai/sellbird sellbird
python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install -q -e sellbird
# Our config wins over the upstream template (sellbird.local.yaml is read first).
cp "$ROOT/config/sellbird/sellbird.local.yaml" sellbird/sellbird.local.yaml
mkdir -p sellbird/skills && cp "$ROOT/config/sellbird/email_rules.md" sellbird/skills/email_rules.md
[ -f sellbird/.env ] || cp sellbird/.env.example sellbird/.env
"$ROOT/leads/scripts/check_approval_gate.sh"
echo "done. Next: leads/scripts/run_scrape.sh"
