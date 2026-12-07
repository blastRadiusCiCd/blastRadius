#!/bin/bash
# Guardian: trigger-native replacement for the six */5 cron guard lines
# (cron swap, 2026-12-03). A systemd-held watcher loop: every cycle it runs
# the same guard scripts cron used to run -- each guard checks its unit's
# live state and restarts it only if down (state-change trigger), and the
# journalist guard also performs its log rotation. No cron is involved.
# Interval: GUARDIAN_INTERVAL seconds (default 300, same cadence cron had).
# Modes: (none) = loop forever; --once = one cycle and exit (proofs/manual).
set -u
export XDG_RUNTIME_DIR=/run/user/1000
WS=/home/blast-radius/workspace
LOG="$WS/toolshop/guardian/guardian.log"
INTERVAL="${GUARDIAN_INTERVAL:-300}"
GUARDS="
$WS/toolshop/dispatcher/dispatcher-guard.sh
$WS/toolshop/conveyor/scaler-guard.sh
$WS/toolshop/flare/flare-guard.sh
$WS/toolshop/journalist/journalist-guard.sh
$WS/toolshop/dispatcher/graph-writer-guard.sh
$WS/toolshop/dispatcher/seat-feed-guard.sh
"
_shape_a() {
  local _h
  _h=$(printf '%s:%s:%s' "guardian" "$1" "none" | sha256sum | cut -c1-16)
  printf 'ts=%s hash=%s entity=guardian action=%s item_id=none status=%s msg="%s"%s\n' \
    "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$_h" "$1" "$2" "$3" "${4:-}" >> "$LOG"
}
cycle() {
  local g
  for g in $GUARDS; do
    [ -x "$g" ] && bash "$g" >/dev/null 2>&1
  done
  # Log-derived daemon health (2026-12-03): freshness / error-pattern /
  # restart-churn verdicts per core daemon, from their logs. Silent on
  # no-change; a break writes a manifest for the maintenance actor.
  python3 "$WS/toolshop/daemon-health/daemon_health.py" >/dev/null 2>&1 || true
  _shape_a cycle ok "guardian cycle complete" " interval_s=$INTERVAL"
}
if [ "${1:-}" = "--once" ]; then
  cycle
  exit 0
fi
_shape_a started ok "guardian watcher started" " interval_s=$INTERVAL"
while true; do
  cycle
  sleep "$INTERVAL"
done
