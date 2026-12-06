#!/usr/bin/env python3
"""Battery test exercising real tool behaviour."""

import json
import subprocess
import sys
from pathlib import Path


def run_battery() -> None:
    tool_root = Path(__file__).parent
    event_path = tool_root / "event.json"
    decision_path = tool_root / "decision.json"

    # Realistic test event matching the exact fingerprint this tool owns
    test_event = {
        "kind": "sentinel-activity",
        "subject": "sentinel-heartbeat-missing-violation",
        "fingerprint": "2875a6b35aa5f173",
        "details": {
            "sentinel_id": "sentinel-core-01",
            "last_heartbeat": "2026-12-04T23:47:12Z",
            "expected_interval_seconds": 30,
            "missing_seconds": 184
        },
        "source": "repetition-scanner"
    }

    event_path.write_text(json.dumps(test_event, indent=2), encoding="utf-8")

    result = subprocess.run(
        ["python3", "main.py"],
        cwd=tool_root,
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        print("Battery FAILED: non-zero exit", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    if not decision_path.exists():
        print("Battery FAILED: decision.json not produced", file=sys.stderr)
        sys.exit(1)

    decision = json.loads(decision_path.read_text(encoding="utf-8"))

    assert decision["tool"] == "repscan-sentinel-heartbeat-missing-violation"
    assert decision["fingerprint"] == "2875a6b35aa5f173"
    assert decision["severity"] == "critical"
    assert decision["action"] == "notify_phone"
    assert decision["confidence"] == 1.0

    print("Battery PASSED")
    print(json.dumps(decision, indent=2))




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (run_battery())),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
