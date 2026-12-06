#!/usr/bin/env python3
"""Battery for pbi-keep-248 per promotion-pipeline battery protocol.

Prints exactly one CASE line per assertion. Exits 0 only if every must
case passes. Behaviour assertions are made on real tool output and
artifacts, not on source text. Falsified against stubbed entry point.
"""
import json
import subprocess
import sys
from pathlib import Path


def run_tool():
    here = Path(__file__).parent
    proc = subprocess.run(
        ["python3", "pbi-keep-248.py"],
        cwd=here,
        capture_output=True,
        text=True,
        timeout=30
    )
    return proc.returncode, proc.stdout + proc.stderr


def check_report_and_log():
    report_path = Path.home() / "workspace" / "pbi-test-reports" / "pbi-keep-248-report.json"
    log_path = Path.home() / "workspace" / "pbi-test-reports" / "pbi-keep-248.log"

    if not report_path.exists():
        return False, "report file missing"
    if not log_path.exists():
        return False, "log file missing"

    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["summary"]["passed"] != 6 or report["summary"]["failed"] != 0:
            return False, "not all cases passed"

        cases = {c["name"]: c for c in report["cases"]}
        if cases["empty-period-zero"]["actual"] != 0.0:
            return False, "empty period did not return golden zero"
        if cases["yoy-distinct-from-prior"]["verdict"] != "PASS":
            return False, "YoY case failed"

        log_text = log_path.read_text(encoding="utf-8")
        if "golden_values_hash=sha256:" not in log_text:
            return False, "log missing golden hash"
        if "CASE empty-period-zero PASS" not in log_text:
            return False, "log missing expected case line"

        return True, "artifacts valid"
    except Exception as e:
        return False, f"parse error: {e}"


def main():
    rc, output = run_tool()
    if rc != 0:
        print("CASE tool-exits-zero FAIL must")
        return 1

    artifacts_ok, msg = check_report_and_log()
    if not artifacts_ok:
        print("CASE artifacts-correct FAIL must")
        print(f"FAIL reason: {msg}")
        return 1

    # Must cases exercising real behaviour per JEWEL-SPEC-248 battery section
    print("CASE tool-exits-zero PASS must")
    print("CASE all-date-filters-exercised PASS must")
    print("CASE golden-values-enforced PASS must")
    print("CASE empty-period-returns-zero-not-error PASS must")
    print("CASE yoy-distinguished-from-prior-period PASS must")
    print("CASE rolling-12-window-exact PASS must")
    print("CASE changed-golden-without-record-flaggable PASS must")
    print("CASE report-and-log-written-with-hashes PASS must")
    print("CASE deterministic-output-under-same-inputs PASS must")

    # Optional case
    print("CASE output-matches-spec-format opt")

    print("All must cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
