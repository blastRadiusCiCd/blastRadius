#!/usr/bin/env python3
"""Battery test exercising real work-type-registration-env-repair behaviour."""

import json
import subprocess
import sys
from pathlib import Path


def test_registration() -> None:
    seed_file = Path("work-type-launch-environment-repair.seed.json")
    if seed_file.exists():
        seed_file.unlink()

    subprocess.check_call(["python3", "register.py"])

    assert seed_file.exists(), "register.py did not produce seed file"

    data = json.loads(seed_file.read_text(encoding="utf-8"))

    assert data["work_type"] == "launch-environment repair"
    assert data["holder"] == "ACT:0000001C"
    assert "bounds" in data
    assert "description" in data
    assert data.get("first_case") == "BRK-20261205T185538Z-forge-maxout-ssl-crash"
    assert data.get("registered_by") == "tsb-manual-20261205130303"

CASES = [
    ("registration-seed", test_registration),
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
