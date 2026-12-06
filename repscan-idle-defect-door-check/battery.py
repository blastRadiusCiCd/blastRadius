#!/usr/bin/env python3
"""Battery for repscan-idle-defect-door-check (CASE protocol)."""

import json
import subprocess
import sys
from pathlib import Path


def run_entry():
    root = Path(__file__).parent
    result = subprocess.run(
        [sys.executable, str(root / "entry.py")],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
    assert result.stdout.strip(), "No output produced"
    return json.loads(result.stdout.strip())


def case_output_shape():
    data = run_entry()
    required = {"tool", "timestamp", "idle", "status", "defect_count",
                "door_id", "details", "action"}
    assert required.issubset(data.keys()), \
        f"Missing fields: {required - set(data.keys())}"


def case_output_values():
    data = run_entry()
    assert data["tool"] == "repscan-idle-defect-door-check"
    assert data["status"] in ("clean", "defect")
    assert isinstance(data["defect_count"], int)
    assert isinstance(data["idle"], bool)


CASES = [
    ("output-shape", case_output_shape),
    ("output-values", case_output_values),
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
