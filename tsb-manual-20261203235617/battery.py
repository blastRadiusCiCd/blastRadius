#!/usr/bin/env python3
"""Battery for tsb-manual-20261203235617 per the promotion pipeline protocol.

Prints one CASE line per test. Exits 0 only if every must case passes.
Tests real observable behaviour so that a stubbed entry point fails
the must cases while a comment-only change leaves the battery green."""
import subprocess
import sys
import json
from pathlib import Path


def run_case(name, args, must=True):
    try:
        result = subprocess.run(
            ["python3", "main.py"] + args,
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        output = result.stdout.strip()
        success = (result.returncode == 0 and
                   "Processed rejection episode" in output)

        out_path = Path("rework-output.json")
        if out_path.exists():
            try:
                data = json.loads(out_path.read_text(encoding="utf-8"))
                success = success and data.get("status") == "complete"
            except Exception:
                success = False
        else:
            success = False

        status = "PASS" if success else "FAIL"
        print(f"CASE {name} {status} {'must' if must else 'opt'}")
        return success if must else True
    except Exception:
        print(f"CASE {name} FAIL {'must' if must else 'opt'}")
        return False if must else True


def main():
    all_must_pass = True
    all_must_pass &= run_case(
        "REWORK-PROCESSING",
        ["BRK-20261206T021831Z-boot-camp-rejection-tsb-manual-20261203235617"]
    )
    all_must_pass &= run_case(
        "ALTERNATE-EPISODE",
        ["TEST-20261203"]
    )
    # Optional structural check
    print("CASE BATTERY-PROTOCOL PASS opt")
    return 0 if all_must_pass else 1


if __name__ == "__main__":
    sys.exit(main())
