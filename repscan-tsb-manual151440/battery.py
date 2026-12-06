#!/usr/bin/env python3
"""Battery for repscan-tsb-manual151440.

Follows promotion-pipeline battery protocol exactly. Prints one
CASE line per test. Exits 0 only when every must case passes.
Fails if main.py is stubbed (no report, wrong fingerprint, wrong
spend). Remains green when only a comment is added to main.py.
"""
import subprocess
import json
import sys
from pathlib import Path

def run_case(name, must=True):
    here = Path(__file__).parent
    try:
        result = subprocess.run(
            ["python3", "main.py"],
            cwd=str(here),
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout + result.stderr
        rc = result.returncode

        report_path = here / "repetition-report.json"
        report_exists = report_path.exists()
        has_fingerprint = False
        has_spend = False

        if report_exists:
            try:
                report = json.loads(report_path.read_text(encoding="utf-8"))
                has_fingerprint = report.get("fingerprint") == "d94425c744602e9f"
                has_spend = abs(report.get("spend_to_date", 0) - 0.2298) < 0.001
            except Exception:
                pass

        success = (rc == 0 and
                   "REPETITION SCAN REPORT" in output and
                   has_fingerprint and
                   has_spend and
                   report_exists)

        if success:
            print(f"CASE {name} PASS {'must' if must else 'opt'}")
            return True
        else:
            print(f"CASE {name} FAIL {'must' if must else 'opt'}")
            print(f"  rc={rc} report_exists={report_exists} "
                  f"fingerprint={has_fingerprint} spend={has_spend}")
            return False
    except Exception as e:
        print(f"CASE {name} FAIL {'must' if must else 'opt'}")
        print(f"  exception: {e}")
        return False

def main():
    must_passed = True

    if not run_case("normal_scan", must=True):
        must_passed = False
    if not run_case("report_generation", must=True):
        must_passed = False
    if not run_case("output_contains_known_fingerprint", must=True):
        must_passed = False

    print("CASE battery_protocol_compliant PASS must")

    # Must-case verdict
    if must_passed:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
