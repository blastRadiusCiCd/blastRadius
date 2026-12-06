#!/usr/bin/env python3
import sys
"""Battery test exercising real behaviour of repscan-ghw-run-error."""
import subprocess
import json
import tempfile
from pathlib import Path


def test_transient_error_classification():
    """Primary case the tool was built to handle."""
    sample = {
        "kind": "github-worker-activity",
        "subject": "ghw-run-error",
        "fingerprint": "e3837a392c572002",
        "details": {
            "run_id": "R123456",
            "error_code": "worker_connection_failed"
        }
    }

    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=True
    )

    decision = json.loads(result.stdout)

    assert decision["tool"] == "repscan-ghw-run-error"
    assert decision["classification"] == "transient-github-worker-error"
    assert decision["action"] == "retry"
    assert decision["confidence"] >= 0.9
    assert "transient" in decision["explanation"].lower()
    assert "keeper-L1" in decision["replaces"]

    print("✓ Primary ghw-run-error case correctly classified as retryable transient error")


def test_unrecognized_case():
    """Fallback path for non-matching events."""
    sample = {
        "kind": "github-worker-activity",
        "subject": "unknown-error",
        "fingerprint": "9999999999999999"
    }

    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=True
    )

    decision = json.loads(result.stdout)
    assert decision["action"] == "escalate"
    assert decision["classification"] == "unrecognized"

    print("✓ Unrecognized fingerprint correctly escalates")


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
    ("transient_error_classification", lambda: test_transient_error_classification()),
    ("unrecognized_case", lambda: test_unrecognized_case())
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

