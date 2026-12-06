#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-cami-check-transport-error."""
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict


def run_case(name: str, record: Dict) -> bool:
    print(f"→ {name}")
    try:
        result = subprocess.run(
            [sys.executable, "main.py"],
            input=json.dumps(record),
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        output = json.loads(result.stdout.strip())
        print(f"    classification : {output.get('classification')}")
        print(f"    recommendation : {output.get('recommendation')}")
        print(f"    confidence     : {output.get('confidence')}")
        assert output["fingerprint"] == "e1a068564cbd6824"
        assert output["actionable"] is True
        return True
    except Exception as e:
        print(f"    FAILED: {e}")
        if hasattr(e, "stderr") and e.stderr:
            print(e.stderr)
        return False


def main() -> int:
    cases = [
        ("timeout-deadline", {
            "subject": "cami-check-transport-error",
            "error_type": "deadline_exceeded",
            "transport": "grpc",
            "details": "Deadline exceeded after 30s"
        }),
        ("ssl-handshake", {
            "subject": "cami-check-transport-error",
            "error_type": "certificate_error",
            "transport": "https",
            "details": "SSL handshake failure: certificate expired"
        }),
        ("connection-refused", {
            "subject": "cami-check-transport-error",
            "error_type": "connection_refused",
            "transport": "tcp",
            "details": "Connection refused by upstream"
        })
    ]

    passed = 0
    for name, record in cases:
        ok = run_case(name, record)
        print(f"CASE {name} {'PASS' if ok else 'FAIL'} must")
        passed += 1 if ok else 0
    print(f"\nBattery result: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
