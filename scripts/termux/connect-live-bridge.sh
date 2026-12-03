#!/usr/bin/env bash
set -euo pipefail
REPO="${TERMUX_BRIDGE_REPO:-timerloggedout-spec/termux-monorepo}"
REF="${TERMUX_BRIDGE_REF:-master}"
PATH_IN_REPO="${TERMUX_BRIDGE_PATH:-ops/termux-bridge/current.json}"
KEY="${TERMUX_MCP_SSH_KEY:-$HOME/.ssh/termux_mcp_client}"
command -v gh >/dev/null || { echo "gh is required" >&2; exit 1; }
command -v ssh >/dev/null || { echo "ssh is required" >&2; exit 1; }
command -v python >/dev/null || { echo "python is required" >&2; exit 1; }
test -r "$KEY" || { echo "SSH key not found: $KEY" >&2; exit 1; }
json="$(gh api "repos/$REPO/contents/$PATH_IN_REPO?ref=$REF" --jq '.content' | tr -d '\n' | base64 -d)"
status="$(printf '%s' "$json" | python -c 'import json,sys; print(json.load(sys.stdin).get("status",""))')"
host="$(printf '%s' "$json" | python -c 'import json,sys; print(json.load(sys.stdin).get("endpoint") or "")')"
port="$(printf '%s' "$json" | python -c 'import json,sys; print(json.load(sys.stdin).get("port") or "")')"
user="$(printf '%s' "$json" | python -c 'import json,sys; print(json.load(sys.stdin).get("ssh_user") or "")')"
expires="$(printf '%s' "$json" | python -c 'import json,sys; print(json.load(sys.stdin).get("expires_at") or "")')"
python - "$json" <<'PY' || { echo "bridge manifest target, endpoint, or expiry invalid"; exit 1; }
import json, re, sys
from datetime import datetime, timezone
d = json.loads(sys.argv[1])
if d.get("status") != "active" or d.get("device_id") != "tmx-node-primary" or d.get("device_role") != "bridge":
    raise SystemExit(1)
host, port, user, expires = d.get("endpoint"), d.get("port"), d.get("ssh_user"), d.get("expires_at")
if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9.-]+", host):
    raise SystemExit(1)
if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
    raise SystemExit(1)
if not isinstance(user, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", user):
    raise SystemExit(1)
try:
    expiry = datetime.fromisoformat(expires.replace("Z", "+00:00"))
except (AttributeError, ValueError):
    raise SystemExit(1)
if expiry.tzinfo is None or expiry.astimezone(timezone.utc) <= datetime.now(timezone.utc):
    raise SystemExit(1)
PY
test "$status" = "active" || { echo "bridge is $status; wait for device publisher"; exit 1; }
test -n "$host" && test -n "$port" && test -n "$user" && test -n "$expires" || { echo "bridge manifest incomplete"; exit 1; }
exec ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -p "$port" "$user@$host"
