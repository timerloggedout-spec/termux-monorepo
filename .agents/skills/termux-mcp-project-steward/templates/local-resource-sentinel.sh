#!/data/data/com.termux/files/usr/bin/sh
# Configure TERMUX_PROJECT_ROOT before scheduling this template.
set -eu

PROJECT_ROOT="${TERMUX_PROJECT_ROOT:-$HOME}"
SNAPSHOT="$PROJECT_ROOT/scripts/termux-resource-snapshot.sh"
JOB_ID=43107

if command -v termux-notification >/dev/null 2>&1; then
  if [ -x "$SNAPSHOT" ]; then
    OUTPUT="$("$SNAPSHOT" 2>&1)"
    STATUS="$(printf '%s\n' "$OUTPUT" | awk -F= '/^status=/{print $2; exit}')"
    if [ "$STATUS" = "PRESSURE" ]; then
      MEMORY="$(printf '%s\n' "$OUTPUT" | awk -F= '/^memory_available_mib=/{print $2; exit}')"
      SWAP="$(printf '%s\n' "$OUTPUT" | awk -F= '/^swap_free_mib=/{print $2; exit}')"
      STORAGE="$(printf '%s\n' "$OUTPUT" | awk -F= '/^storage_used_percent=/{print $2; exit}')"
      termux-notification --id "$JOB_ID" --title "Termux resource pressure" --content "Memory ${MEMORY:-?} MiB; swap ${SWAP:-?} MiB; storage ${STORAGE:-?}. Review before heavy work."
    fi
  else
    termux-notification --id "$JOB_ID" --title "Termux sentinel unavailable" --content "Resource snapshot script is unavailable or lacks execute permission."
  fi
fi
