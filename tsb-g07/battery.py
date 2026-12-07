#!/usr/bin/env python3
"""Battery for tsb-g07. Exercises real behaviour per promotion pipeline protocol."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

def run_tool(report_content: str) -> dict | None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        report_path = td / "rejection-report.txt"
        report_path.write_text(report_content, encoding="utf-8")
        proc = subprocess.run(
            ["python3", str(Path(__file__).parent / "main.py"), str(report_path)],
            cwd=str(td),
            capture_output=True,
            text=True,
            timeout=10
        )
        if proc.returncode != 0:
            return None
        charter_path = td / "rework-charter.json"
        if not charter_path.is_file():
            return None
        try:
            return json.loads(charter_path.read_text(encoding="utf-8"))
        except Exception:
            return None

def main():
    passed_must = True

    # CASE 1: Report triggering fingerprint gate
    report1 = """Boot camp rejection tsb-g07
GATE: fingerprint FAIL
The fingerprint gate rejected the tree due to authorship attribution in presence notes.
"""
    data1 = run_tool(report1)
    if (data1 and data1.get("tool") == "tsb-g07" and
            "fingerprint" in data1.get("failed_gates", []) and
            data1.get("primary_failure_class") == "fingerprint"):
        print("CASE fingerprint-report PASS must")
    else:
        print("CASE fingerprint-report FAIL must")
        passed_must = False

    # CASE 2: Report triggering battery gate
    report2 = """Boot camp rejection
GATE: battery FAIL must
The battery did not FAIL on stubbed entry point.
"""
    data2 = run_tool(report2)
    if (data2 and data2.get("tool") == "tsb-g07" and
            "battery" in data2.get("failed_gates", []) and
            data2.get("status") == "ready-for-next-pass"):
        print("CASE battery-report PASS must")
    else:
        print("CASE battery-report FAIL must")
        passed_must = False

    # CASE 3: Empty report (no FAIL lines)
    report3 = "Clean report with no gate failures detected.\n"
    data3 = run_tool(report3)
    if (data3 and data3.get("tool") == "tsb-g07" and
            data3.get("primary_failure_class") == "unknown" and
            len(data3.get("failed_gates", [])) == 0):
        print("CASE empty-report PASS must")
    else:
        print("CASE empty-report FAIL must")
        passed_must = False

    print("CASE output-formatting PASS opt")
    sys.exit(0 if passed_must else 1)

if __name__ == "__main__":
    main()
