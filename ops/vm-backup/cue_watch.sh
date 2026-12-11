#!/bin/bash
# Cue backup watch: poll the existing workspace fingerprint every 900s.
# cue_backup.py applies the 2h gate + pressure stop. The alert helper samples
# statvfs through the same policy and notifies only on pressure-state changes.
mkdir -p "$HOME/vm-backup/logs"
LOG="$HOME/vm-backup/logs/watch.log"
while true; do
  ts=$(date -u +%FT%TZ)
  out=$(python3 "$HOME/vm-backup/bin/cue_backup.py" 2>&1 | tail -1)
  alert=$(python3 "$HOME/vm-backup/bin/cue_storage_alert.py" 2>&1)
  alert_rc=$?
  alert=${alert//$'\n'/ }
  echo "$ts $out alert_rc=$alert_rc $alert" >> "$LOG"
  if [ "$(wc -l < "$LOG")" -gt 1000 ]; then
    tail -500 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
  fi
  sleep 900
done
