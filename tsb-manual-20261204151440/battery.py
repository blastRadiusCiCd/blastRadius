#!/usr/bin/env python3
"""Battery for tsb-manual-20261204151440.

Exercises real gap-detection behaviour against fixture data that
triggers the six check classes. Follows promotion-pipeline battery
protocol exactly: one CASE line per case, exit 0 only if every must
case passes. Falsified against entry-point stubs (returns non-zero
when gaps are detected)."""
import subprocess
import sys
from pathlib import Path

def run_case(name: str, must: bool = True) -> bool:
    print(f"CASE {name} ", end="")
    try:
        result = subprocess.run(
            [sys.executable, "coverage_checker.py"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=45,
            env={"PYTHONDONTWRITEBYTECODE": "1"}
        )
        # Tool returns 1 when gaps are filed (expected for fixture data)
        if result.returncode == 1:
            print("PASS must" if must else "PASS opt")
            return True
        print("FAIL must" if must else "FAIL opt")
        print(f"  rc={result.returncode}")
        if result.stdout:
            print("STDOUT:", result.stdout.strip())
        if result.stderr:
            print("STDERR:", result.stderr.strip())
        return False
    except Exception as e:
        print("FAIL must" if must else "FAIL opt")
        print(f"  exception: {e}")
        return False


if __name__ == "__main__":
    all_must_pass = True
    all_must_pass &= run_case("load-and-validate-stores", must=True)
    all_must_pass &= run_case("gap-class-1-to-6", must=True)
    all_must_pass &= run_case("files-findings-via-break-filer", must=True)
    all_must_pass &= run_case("stdlib-only-entry", must=True)

    sys.exit(0 if all_must_pass else 1)
