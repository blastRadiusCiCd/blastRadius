#!/usr/bin/env python3
"""
Battery test for repscan-dms-ok-check.

Exercises the tool's real deterministic behaviour for the exact
shape it was built to replace.
"""

import json
import subprocess
import sys
from pathlib import Path


def run_battery() -> None:
    sample_activity = {
        "kind": "dms-activity",
        "subject": "dms-ok-check",
        "id": "test-20261205-001",
        "timestamp": "2026-12-05T10:00:00Z",
        "payload": {
            "check_id": "chk-9876",
            "status": "ok",
            "source": "dms-L3"
        }
    }

    tool_path = Path(__file__).parent / "check.py"

    result = subprocess.run(
        [sys.executable, str(tool_path)],
        input=json.dumps(sample_activity),
        capture_output=True,
        text=True,
        check=True
    )

    output = json.loads(result.stdout)

    assert output["type"] == "dms-ok-check", f"Wrong type: {output.get('type')}"
    assert output["status"] == "ok", f"Wrong status: {output.get('status')}"
    assert output["deterministic"] is True, "Missing deterministic flag"
    assert "fingerprint" in output, "Missing fingerprint"
    assert output["fingerprint"] == "1ab9d152c9c6cdca"

    print("✓ Battery test passed")
    print("  Tool correctly returns deterministic response for dms-ok-check shape.")
    print(f"  Output fingerprint: {output['fingerprint']}")

CASES = [("dms-ok-check", run_battery)]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if _failed else 0)
