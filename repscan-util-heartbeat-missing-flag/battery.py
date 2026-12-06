#!/usr/bin/env python3
"""
Battery test for repscan-util-heartbeat-missing-flag.

Exercises the real behaviour of the heartbeat flag fixer.
"""

import subprocess
import sys
from pathlib import Path


def run_battery() -> None:
    test_cases = [
        # Basic case with util.
        (
            "    util.heartbeat(current_time)\n",
            "    util.heartbeat(current_time, flag=True)\n"
        ),
        # No arguments
        (
            "    heartbeat()\n",
            "    heartbeat(flag=True)\n"
        ),
        # Multiple arguments
        (
            "    util.heartbeat(data, timestamp=now)\n",
            "    util.heartbeat(data, timestamp=now, flag=True)\n"
        ),
        # Already has flag (must not change)
        (
            "    util.heartbeat(ts, flag=False)\n",
            "    util.heartbeat(ts, flag=False)\n"
        ),
        # Multiple calls in one snippet
        (
            """def report():
    heartbeat(start)
    util.heartbeat(end)
""",
            """def report():
    heartbeat(start, flag=True)
    util.heartbeat(end, flag=True)
"""
        ),
    ]

    tool_path = Path(__file__).parent / "main.py"

    for i, (input_text, expected) in enumerate(test_cases):
        result = subprocess.run(
            [sys.executable, str(tool_path)],
            input=input_text,
            capture_output=True,
            text=True,
            check=True,
        )
        actual = result.stdout
        assert actual == expected, (
            f"Test case {i+1} failed.\n"
            f"Expected: {expected!r}\n"
            f"Actual:   {actual!r}"
        )

    print("All battery tests passed. The repscan-util-heartbeat-missing-flag tool is functioning correctly.")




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
