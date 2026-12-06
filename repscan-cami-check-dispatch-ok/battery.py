#!/usr/bin/env python3
"""
Battery test for repscan-cami-check-dispatch-ok.
Exercises the tool's real deterministic behaviour.
"""
import json
import subprocess
import sys
from pathlib import Path


def run_battery() -> None:
    test_cases = [
        {
            "name": "valid_dispatch_ok",
            "input": {
                "kind": "checker-activity",
                "subject": "cami-check-dispatch-ok",
                "fingerprint": "93d454b6fafd1e93",
                "timestamp": "2026-12-05T10:23:14Z",
                "payload": {
                    "dispatch_id": "DISP-478291",
                    "order_id": "ORD-938472",
                    "customer_id": "CUST-118293",
                    "status": "ok",
                    "details": "All CAMI dispatch checks passed"
                }
            },
            "expect_verified": True,
            "expect_status": "ok"
        },
        {
            "name": "missing_dispatch_id",
            "input": {
                "kind": "checker-activity",
                "subject": "cami-check-dispatch-ok",
                "fingerprint": "93d454b6fafd1e93",
                "timestamp": "2026-12-05T10:24:01Z",
                "payload": {
                    "status": "ok"
                }
            },
            "expect_verified": False,
            "expect_status": "ok"
        }
    ]

    entry_path = Path("entry.py")
    failures = 0

    for case in test_cases:
        try:
            result = subprocess.run(
                [sys.executable, str(entry_path)],
                input=json.dumps(case["input"]),
                capture_output=True,
                text=True,
                check=False,
                timeout=5.0
            )

            if result.returncode != 0:
                print(f"CASE {case['name'].replace('_', '-')} FAIL must")
                print(f"  non-zero exit: {result.stdout} {result.stderr}")
                failures += 1
                continue

            output = json.loads(result.stdout)

            assert output["tool"] == "repscan-cami-check-dispatch-ok"
            assert output["verified"] == case["expect_verified"]
            assert output["status"] == case["expect_status"]
            assert "dispatch_id" in output
            assert "processed_at" in output

            print(f"CASE {case['name'].replace('_', '-')} PASS must")

        except Exception as e:
            print(f"CASE {case['name'].replace('_', '-')} FAIL must")
            print(f"  {type(e).__name__}: {e}")
            failures += 1

    if failures == 0:
        print("\nBattery passed: all tests successful.")
        sys.exit(0)
    else:
        print(f"\nBattery failed: {failures} test(s) failed.")
        sys.exit(1)


if __name__ == "__main__":
    run_battery()
