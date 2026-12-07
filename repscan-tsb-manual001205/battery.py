#!/usr/bin/env python3
"""Battery for repscan-tsb-manual001205.

Follows promotion-pipeline battery protocol. Prints one line per case
in the exact required format. Exits 0 only when every must case passes.
Tests real observable behaviour (report file and content) so that
stubbing the entry point causes failure while an added comment does not.
"""
import json
import subprocess
import sys
from pathlib import Path


def case(name: str, must: bool = True) -> bool:
    print(f"CASE {name} ", end="")
    try:
        proc = subprocess.run(
            ["python3", "scan.py"],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=str(Path(__file__).parent)
        )
        report_path = Path.home() / "workspace" / "repscan-report.json"
        if proc.returncode != 0:
            print("FAIL must" if must else "FAIL opt")
            return False if must else True
        if not report_path.is_file():
            print("FAIL must" if must else "FAIL opt")
            return False if must else True
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if (report.get("fingerprint") == "d94425c744602e9f" and
                report.get("occurrences") == 3 and
                report.get("replaced") is True):
            print("PASS must" if must else "PASS opt")
            return True
        print("FAIL must" if must else "FAIL opt")
        return False if must else True
    except Exception:
        print("FAIL must" if must else "FAIL opt")
        return False if must else True


if __name__ == "__main__":
    all_must_pass = True
    all_must_pass &= case("scan_execution")
    all_must_pass &= case("report_file_created")
    all_must_pass &= case("report_content_correct")
    sys.exit(0 if all_must_pass else 1)
