#!/usr/bin/env python3
"""Battery for repscan-bus-seat-blocked (CASE protocol).

Exercises the real entry behaviour: a matching bus-activity event is
resolved, a non-matching event is ignored.
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def run_event(event):
    result = subprocess.run(
        [sys.executable, str(HERE / "entry.py")],
        input=json.dumps(event), capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"entry exited {result.returncode}: {result.stderr}"
    return json.loads(result.stdout)


def matching_event(bus_id, seat_id, reason):
    return {
        "kind": "bus-activity",
        "subject": "bus-seat-blocked",
        "fingerprint": "3a6476700a430a7b",
        "payload": {"bus_id": bus_id, "seat_id": seat_id, "reason": reason},
    }


def case_standard_blocked():
    out = run_event(matching_event("Nova-4", "17B", "overbooking"))
    assert out["status"] == "resolved", out
    assert out["action_taken"] == "seat_unblock_initiated", out


def case_maintenance_block():
    out = run_event(matching_event("Logan-9", "05A", "maintenance_hold"))
    assert out["status"] == "resolved", out


def case_pattern_mismatch_ignored():
    out = run_event({"kind": "bus-activity", "subject": "other",
                     "fingerprint": "deadbeef", "payload": {}})
    assert out["status"] == "ignored", out
    assert out["reason"] == "pattern_mismatch", out


CASES = [
    ("standard-blocked", case_standard_blocked),
    ("maintenance-block", case_maintenance_block),
    ("pattern-mismatch-ignored", case_pattern_mismatch_ignored),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
