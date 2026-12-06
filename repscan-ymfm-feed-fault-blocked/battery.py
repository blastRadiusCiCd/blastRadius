#!/usr/bin/env python3
"""Battery for repscan-ymfm-feed-fault-blocked (CASE protocol)."""

import json
import subprocess
import sys
from pathlib import Path


def run_tool():
    out = Path("report.json")
    if out.exists():
        out.unlink()
    result = subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
    assert out.exists(), "report.json was not created"
    return json.loads(out.read_text())


def case_report_identity():
    report = run_tool()
    assert report["fingerprint"] == "ee7f199d6152851e"
    assert report["subject"] == "ymfm-feed-fault-blocked"
    assert report["status"] == "BLOCKED"


def case_report_counts():
    report = run_tool()
    assert len(report["replaces_passes"]) == 5
    assert report["occurrences_replaced"] == 8


CASES = [
    ("report-identity", case_report_identity),
    ("report-counts", case_report_counts),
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
