#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-ymfm-door-down-event."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


def test_real_behavior() -> None:
    sample_event = {
        "kind": "ymfm-activity",
        "subject": "ymfm-door-down-event",
        "fingerprint": "66ece94ae372f948",
        "door": "primary-feed",
        "status": "down",
        "timestamp": "2026-12-04T16:45:12Z",
        "queue_depth": 17,
        "error_code": "E_DOOR_TIMEOUT"
    }

    with NamedTemporaryFile(mode="w", suffix=".json", delete=True) as tmp:
        json.dump(sample_event, tmp)
        tmp.flush()

        result = subprocess.run(
            [sys.executable, "entry.py", tmp.name],
            capture_output=True,
            text=True,
            check=True
        )

    output = json.loads(result.stdout)

    assert output["title"] == "YMFM Door Down"
    assert "primary-feed" in output["body"]
    assert output["severity"] == "critical"
    assert output["fingerprint"] == "66ece94ae372f948"
    assert "phone" in str(result.stdout.lower()) or "escalate_to" in output

    print("Battery PASSED: Tool exercised real ymfm-door-down-event behaviour.")
    print(json.dumps(output, indent=2))




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (test_real_behavior())),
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
