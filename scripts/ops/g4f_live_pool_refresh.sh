#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

STATE="${G4F_PROBE_STATE:-data/g4f-working/probe-state.json}"
UNIVERSE="${G4F_UNIVERSE:-data/g4f-working/universe.json}"
POOL="${G4F_LIVE_POOL:-data/g4f-working/live-pool.json}"
DB="${ENDPOINTS_DB:-ops/quota/endpoints-db.csv}"
LIMIT="${G4F_PROBE_LIMIT:-100}"
WORKERS="${G4F_PROBE_WORKERS:-6}"
TIMEOUT="${G4F_PROBE_TIMEOUT:-45}"
DEADLINE="${G4F_PROBE_DEADLINE:-1500}"
MAX_AGE="${G4F_MAX_AGE_HOURS:-24}"
RECEIPT="$(mktemp "${TMPDIR:-/tmp}/g4f-probe.XXXXXX.json")"
trap 'rm -f "$RECEIPT"' EXIT

python3 scripts/ops/g4f_live_pool.py \
  --endpoints-db "$DB" --probe-state "$STATE" \
  --universe-output "$UNIVERSE" --output "$POOL" \
  --max-age-hours "$MAX_AGE"

OFFSET=0
if [[ -f "$STATE" ]]; then
  OFFSET="$(python3 -c 'import json,sys; print(max(0, int(json.load(open(sys.argv[1])).get("next_offset", 0))))' "$STATE")"
fi

python3 scripts/ops/g4f_free_smoke.py \
  --source universe --universe "$UNIVERSE" --offset "$OFFSET" \
  --limit "$LIMIT" --workers "$WORKERS" --timeout "$TIMEOUT" \
  --deadline "$DEADLINE" --output "$RECEIPT"

python3 scripts/ops/g4f_live_pool.py \
  --endpoints-db "$DB" --probe-state "$STATE" --probe-receipt "$RECEIPT" \
  --universe-output "$UNIVERSE" --output "$POOL" \
  --max-age-hours "$MAX_AGE"
