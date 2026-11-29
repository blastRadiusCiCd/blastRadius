#!/usr/bin/env bash
# Run every suite under batteries/<tool>/ from that tool directory.
# Entrypoints: battery/run_battery.py and/or battery.py. Node (battery.mjs) is not executed.
# Skip list: ci-skip.txt, lines "<tool> <reason>". '#' comments and blank lines ignored.
set -u

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

LOG="${ROOT}/battery-results.log"
SKIP_FILE="${ROOT}/ci-skip.txt"
: >"$LOG"

export PYTHONUNBUFFERED=1

pass_count=0
fail_count=0
skip_count=0
nobattery_count=0

log() {
  printf '%s\n' "$*" | tee -a "$LOG"
}

skip_reason_for() {
  local tool="$1"
  local line name rest
  [[ -f "$SKIP_FILE" ]] || return 1
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    [[ -z "$line" || "${line:0:1}" == "#" ]] && continue
    name="${line%%[[:space:]]*}"
    if [[ "$name" == "$tool" ]]; then
      rest="${line#"$name"}"
      rest="${rest#"${rest%%[![:space:]]*}"}"
      printf '%s' "$rest"
      return 0
    fi
  done <"$SKIP_FILE"
  return 1
}

run_one() {
  local suite_dir="$1"
  local entry="$2"
  local rc
  log "entrypoint: ${entry}"
  : >"$tmp"
  (
    cd "$suite_dir" || exit 97
    timeout 300 python3 "$entry"
  ) >"$tmp" 2>&1
  rc=$?
  if [[ -s "$tmp" ]]; then
    tee -a "$LOG" <"$tmp"
    printf '\n' | tee -a "$LOG"
  else
    log "(no output)"
  fi
  if [[ "$rc" -eq 124 ]]; then
    log "TIMEOUT: exceeded 300s"
  elif [[ "$rc" -ne 0 ]]; then
    log "exit ${rc}"
  fi
  return "$rc"
}

if [[ ! -d "${ROOT}/batteries" ]]; then
  log "No batteries/ directory"
  exit 1
fi

mapfile -t suites < <(find "${ROOT}/batteries" -mindepth 1 -maxdepth 1 -type d | LC_ALL=C sort)

if [[ "${#suites[@]}" -eq 0 ]]; then
  log "No suites under batteries/"
  exit 1
fi

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT

for suite_dir in "${suites[@]}"; do
  name="$(basename "$suite_dir")"
  log "=== suite: ${name} ==="

  reason=""
  if reason="$(skip_reason_for "$name")"; then
    if [[ -z "$reason" ]]; then
      reason="(no reason given)"
    fi
    log "SKIP ${name}: ${reason}"
    log "RESULT ${name}: SKIP"
    skip_count=$((skip_count + 1))
    continue
  fi

  entries=()
  if [[ -f "${suite_dir}/battery/run_battery.py" ]]; then
    entries+=("battery/run_battery.py")
  fi
  if [[ -f "${suite_dir}/battery.py" ]]; then
    entries+=("battery.py")
  fi

  if [[ "${#entries[@]}" -eq 0 ]]; then
    if [[ -f "${suite_dir}/battery.mjs" ]]; then
      log "Found battery.mjs but this runner executes Python only (no Node)."
      log "RESULT ${name}: NO-BATTERY"
    else
      log "No recognized entrypoint (expected battery.py or battery/run_battery.py)."
      log "RESULT ${name}: NO-BATTERY"
    fi
    nobattery_count=$((nobattery_count + 1))
    continue
  fi

  suite_rc=0
  for entry in "${entries[@]}"; do
    if run_one "$suite_dir" "$entry"; then
      :
    else
      suite_rc=$?
    fi
  done

  if [[ "$suite_rc" -eq 0 ]]; then
    log "RESULT ${name}: PASS"
    pass_count=$((pass_count + 1))
  else
    log "RESULT ${name}: FAIL"
    fail_count=$((fail_count + 1))
  fi
done

log "=== summary: pass=${pass_count} fail=${fail_count} skip=${skip_count} nobattery=${nobattery_count} ==="

if [[ "$fail_count" -gt 0 ]]; then
  exit 1
fi
exit 0
