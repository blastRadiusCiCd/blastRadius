#!/usr/bin/env python3
"""Battery for repscan-flip-watch-log-scan (CASE protocol)."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent

SAMPLE_LOG = """[20261128-0051] Starting keep-working@20261128-0051-L1376
kind=phoenix-activity subject=flip-watch-log-scan fingerprint=77cbbd714a971b65
Watch initiated on log scan.
[20261128-0056] keep-working@20261128-0056-L1384
Another flip-watch-log-scan event observed.
[20261128-0106] keep-working@20261128-0106-L1390
Final occurrence in this log.
"""


def run_scan(log_text):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        log_path = tmp / "phoenix-activity.log"
        report_path = tmp / "scan_report.json"
        log_path.write_text(log_text)
        result = subprocess.run(
            [sys.executable, str(HERE / "entry.py"), str(log_path), str(report_path)],
            capture_output=True, text=True, check=False)
        assert result.returncode == 0, f"tool failed: {result.stderr}"
        assert report_path.exists(), "scan_report.json was not produced"
        return json.loads(report_path.read_text())


def case_detects_three_flips():
    report = run_scan(SAMPLE_LOG)
    assert report["tool"] == "repscan-flip-watch-log-scan"
    assert report["total_occurrences"] == 3, report["total_occurrences"]
    assert len(report["flips"]) == 3
    assert report["flips"][0]["fingerprint"] == "77cbbd714a971b65"


def case_empty_log_zero():
    report = run_scan("no markers here\n")
    assert report["total_occurrences"] == 0, report
    assert report["flips"] == []


def case_missing_file_fails():
    result = subprocess.run(
        [sys.executable, str(HERE / "entry.py"), "/nonexistent/nope.log"],
        capture_output=True, text=True, check=False)
    assert result.returncode != 0, "missing input file must exit nonzero"


CASES = [
    ("detects-three-flips", case_detects_three_flips),
    ("empty-log-zero", case_empty_log_zero),
    ("missing-file-fails", case_missing_file_fails),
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
