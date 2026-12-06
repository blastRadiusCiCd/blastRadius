#!/usr/bin/env python3
"""Battery test exercising real tool behaviour for repscan-ymfm-door-probe-all-active."""
import subprocess
import json
import sys
from pathlib import Path


def run_battery():
    tool_path = Path(__file__).parent / "main.py"
    test_event = {
        "kind": "ymfm-activity",
        "subject": "ymfm-door-probe-all-active",
        "fingerprint": "9a1da2217464ab20",
        "occurrences": 152,
        "example_passes": ["door-watch-L2", "door-watch-L5"]
    }

    result = subprocess.run(
        [sys.executable, str(tool_path)],
        input=json.dumps(test_event),
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0:
        print("Battery FAILED: non-zero exit", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("Battery FAILED: invalid JSON output", file=sys.stderr)
        print(result.stdout, file=sys.stderr)
        sys.exit(1)

    assert output["status"] == "resolved", f"Unexpected status: {output.get('status')}"
    assert output["fingerprint"] == "9a1da2217464ab20", "Fingerprint mismatch"
    assert output["deterministic"] is True, "Missing deterministic flag"

    print("Battery PASSED: repscan-ymfm-door-probe-all-active")
    print(f"Resolution: {output['result']}")
    return 0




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
