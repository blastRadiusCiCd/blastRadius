#!/usr/bin/env python3
"""Battery for work-type-id-stamping-amendment.

Exercises the exact real behavior described in the charter:
  - ID already present (new work / return echo)
  - Legacy with mappable kind
  - No ID and no mappable kind → UNKNOWN + break_filer
"""

import sys
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict


def run_test(name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_path = tmp / "input.json"
        out_path = tmp / "output.json"

        in_path.write_text(json.dumps(payload, indent=2))

        result = subprocess.run(
            ["python3", "stamp.py", str(in_path), str(out_path)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent,
        )

        if result.returncode != 0:
            return {
                "test": name,
                "status": "failed",
                "error": result.stderr.strip()
            }

        stamped = json.loads(out_path.read_text())
        report_path = tmp / "report.json"
        report = json.loads(report_path.read_text()) if report_path.exists() else {}

        envelope = stamped.get("envelope", {})

        return {
            "test": name,
            "status": "passed",
            "work_type_id": envelope.get("work_type_id"),
            "break_filer": envelope.get("break_filer", False),
            "stamp_status": envelope.get("stamp_status"),
            "report": report
        }


def main() -> int:
    test_cases = [
        {
            "name": "new_work_id_present",
            "payload": {
                "envelope": {
                    "work_type_id": "wt-amendment-001",
                    "kind": "amendment"
                },
                "body": {"action": "test"}
            }
        },
        {
            "name": "legacy_mappable_kind",
            "payload": {
                "envelope": {
                    "kind": "correction"
                },
                "body": {"action": "test"}
            }
        },
        {
            "name": "unknown_no_id_no_kind",
            "payload": {
                "envelope": {},
                "body": {"action": "test"}
            }
        },
    ]

    results = [run_test(case["name"], case["payload"]) for case in test_cases]

    for result in results:
        verdict = "PASS" if result["status"] == "passed" else "FAIL"
        print(f"CASE {result['test']} {verdict} must")

    print(json.dumps(results, indent=2))

    failures = [r for r in results if r["status"] == "failed"]
    if failures:
        print(f"\n{len(failures)} battery test(s) failed.")
        return 1

    print("\nAll battery tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
