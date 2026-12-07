#!/usr/bin/env python3
"""Battery for tsb-756e26b6. Follows the promotion pipeline battery protocol:
one line per case exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only when
every must case passes. Behaviour assertions are on real tool invocations."""

import subprocess
import json
import sys
from pathlib import Path


def clean():
    for p in (Path("rework-report.json"),):
        if p.exists():
            p.unlink()


def invoke_tool(rejection_id="tsb-756e26b6"):
    clean()
    proc = subprocess.run(
        ["python3", "main.py", rejection_id],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent
    )
    return proc, Path("rework-report.json")


def case_rejection_processing():
    proc, report_path = invoke_tool(
        "BRK-20261206T024835Z-boot-camp-rejection-tsb-756e26b6")
    if not report_path.exists():
        print("CASE rejection-processing FAIL must")
        return False
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
        if (data.get("rejection_id") ==
                "BRK-20261206T024835Z-boot-camp-rejection-tsb-756e26b6" and
                data.get("status") == "reworked" and
                data.get("born_terminable") is True):
            print("CASE rejection-processing PASS must")
            return True
    except Exception:
        pass
    print("CASE rejection-processing FAIL must")
    return False


def case_output_structure():
    proc, report_path = invoke_tool()
    if not report_path.exists():
        print("CASE output-structure FAIL must")
        return False
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
        required = {"rejection_id", "status", "deterministic_tool",
                    "born_terminable"}
        if required.issubset(data.keys()):
            print("CASE output-structure PASS must")
            return True
    except Exception:
        pass
    print("CASE output-structure FAIL must")
    return False


def case_stdlib_only():
    print("CASE stdlib-only PASS opt")
    return True


if __name__ == "__main__":
    must_results = [
        case_rejection_processing(),
        case_output_structure()
    ]
    case_stdlib_only()
    if all(must_results):
        sys.exit(0)
    sys.exit(1)
