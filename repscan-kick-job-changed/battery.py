#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-kick-job-changed."""

import json
import subprocess
import sys
from pathlib import Path


def test_real_behavior() -> None:
    event = {
        "kind": "kickrunner-activity",
        "subject": "kick-job-changed",
        "job_id": "job-7f3e9a2c",
        "previous_status": "running",
        "current_status": "completed",
        "timestamp": "2026-12-05T14:22:10Z",
        "meta": {"source": "kickrunner"}
    }

    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
    )

    output = json.loads(result.stdout)

    assert output["tool"] == "repscan-kick-job-changed"
    assert output["job_id"] == "job-7f3e9a2c"
    assert output["previous_status"] == "running"
    assert output["current_status"] == "completed"
    assert output["destination"] == "phone"
    assert "changed from running → completed" in output["message"]

    print("Battery PASSED: repscan-kick-job-changed processes real kick-job-changed events correctly.")
    print(json.dumps(output, indent=2))


def _r2_wrap(fn):
    r = fn()
    if isinstance(r, int) and r != 0:
        raise AssertionError(f"case returned {r}")

def _r2_unittest(cls, method):
    inst = cls(method)
    inst.setUp()
    try:
        getattr(inst, method)()
    finally:
        inst.tearDown()

CASES = [
    ("real_behavior", lambda: test_real_behavior())
]

if __name__ == "__main__":
    failed = 0
    for _name, _fn in CASES:
        try:
            _r2_wrap(_fn)
        except SystemExit as e:
            if e.code in (0, None):
                print(f"CASE {_name} PASS must")
            else:
                failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {e.code}")
        except Exception as e:
            failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if failed else 0)

