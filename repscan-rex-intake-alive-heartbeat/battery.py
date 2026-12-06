#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-rex-intake-alive-heartbeat."""

import json
import subprocess
from pathlib import Path


def test_real_behaviour():
    """Feed real-shaped input and verify deterministic output."""
    sample = {
        "kind": "rex-activity",
        "subject": "rex-intake-alive-heartbeat",
        "timestamp": "2026-11-28T06:01:39.019205Z",
        "fingerprint": "e280070bb1889122",
        "payload": {"status": "alive", "instance": "intake-01"}
    }

    result = subprocess.run(
        ["python3", str(Path(__file__).parent / "main.py")],
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=True
    )

    output = json.loads(result.stdout.strip())

    assert output["kind"] == "live-heartbeat"
    assert output["subject"] == "intake-alive"
    assert output["status"] == "alive"
    assert output["fingerprint"] == "e280070bb1889122"
    assert output["tool"] == "repscan-rex-intake-alive-heartbeat"
    assert "original" in output

    print("Battery passed: real behaviour exercised correctly")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (test_real_behaviour())),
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
