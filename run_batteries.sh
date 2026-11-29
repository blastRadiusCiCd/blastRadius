#!/usr/bin/env bash
# Run every battery suite under batteries/ that has a runnable entrypoint
# (battery/run_battery.py). Prints a per-suite PASS/FAIL summary and exits
# nonzero if any suite fails.
set -u
cd "$(dirname "$0")"

fail=0
ran=0
for entry in batteries/*/battery/run_battery.py; do
    [ -f "$entry" ] || continue
    suite=$(echo "$entry" | cut -d/ -f2)
    ran=$((ran + 1))
    echo "=== suite: $suite ==="
    if python3 "$entry"; then
        echo "RESULT $suite: PASS"
    else
        echo "RESULT $suite: FAIL"
        fail=1
    fi
    echo
done

echo "=== summary ==="
if [ "$ran" -eq 0 ]; then
    echo "no suites found"
    exit 1
fi
if [ "$fail" -eq 0 ]; then
    echo "ALL SUITES PASS ($ran suites)"
else
    echo "SOME SUITES FAILED"
fi
exit "$fail"
