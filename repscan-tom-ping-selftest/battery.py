#!/usr/bin/env python3
"""Battery for repscan-tom-ping-selftest (CASE protocol).

Runs the entry script and asserts the deterministic output contract:
status/result/fingerprint fields and a timestamp.
"""

import json
import subprocess
import sys
from pathlib import Path


def run_entry():
    root = Path(__file__).parent
    result = subprocess.run(
        [sys.executable, str(root / "entry.py")],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"Non-zero exit: {result.returncode}"
    assert result.stdout.strip(), "No output produced"
    return json.loads(result.stdout.strip())


def case_status_contract():
    data = run_entry()
    assert data["status"] == "success"
    assert data["result"] == "pong"


def case_fingerprint_contract():
    data = run_entry()
    assert data["fingerprint"] == "99294f96cc527625"
    assert "timestamp" in data
    assert "message" in data


CASES = [
    ("status-contract", case_status_contract),
    ("fingerprint-contract", case_fingerprint_contract),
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
