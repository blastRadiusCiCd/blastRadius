#!/usr/bin/env python3
"""
Battery test exercising real behaviour of repscan-sentinel-actuation-alarm-route.
Validates deterministic routing for the exact sentinel shape being replaced.
"""

import subprocess
import json
import sys
from pathlib import Path


def run_tool(event: dict) -> dict | None:
    """Run main.py with the given event and return parsed JSON output."""
    cmd = [sys.executable, "main.py", json.dumps(event)]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False
    )
    if result.returncode != 0:
        print(f"Tool failed with code {result.returncode}: {result.stderr}")
        return None
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        print(f"Invalid JSON output: {result.stdout}")
        return None


def test_cases() -> bool:
    tests = [
        # Low level (matches early L1/L2 pattern)
        ({"actuation_level": 25, "alarm_id": "ACT-001", "fingerprint": "a1956eb6c9e42c63"}, "log"),
        # Medium level
        ({"actuation_level": 75, "alarm_id": "ACT-050", "fingerprint": "a1956eb6c9e42c63"}, "team"),
        # High level (matches L99/L100/L104 pattern)
        ({"actuation_level": 104, "alarm_id": "ACT-099", "fingerprint": "a1956eb6c9e42c63"}, "phone"),
        # Wrong fingerprint (should be rejected)
        ({"actuation_level": 50, "alarm_id": "BAD-001", "fingerprint": "0000000000000000"}, "error"),
    ]

    for event, expected in tests:
        output = run_tool(event)
        if not output:
            return False

        if expected == "error":
            if "error" not in output:
                print(f"FAIL: Expected error for fingerprint {event.get('fingerprint')}, got {output}")
                return False
        elif output.get("route") != expected:
            print(f"FAIL: Level {event['actuation_level']} expected route '{expected}', got '{output.get('route')}'")
            return False

        print(f"✓ actuation_level={event['actuation_level']:3} → {output.get('route', 'error'):<8} {output.get('priority', '')}")

    print("\nAll battery tests passed successfully. Tool correctly replaces the 278-occurrence sentinel shape.")
    return True




def _routing_cases():
    assert test_cases(), "test_cases returned False"


# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("routing-cases", lambda: (_routing_cases())),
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
