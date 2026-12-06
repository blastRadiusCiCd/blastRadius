#!/usr/bin/env python3
import sys
"""Battery test exercising real behaviour of repscan-groq-check-transport-error."""

import json
import subprocess
import tempfile
from pathlib import Path


def run_battery() -> None:
    sample_events = [
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "Connection timeout to Groq API endpoint"}
        },
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "SSL certificate validation failed"}
        },
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "Connection refused by load balancer"}
        },
        {
            "kind": "checker-activity",
            "subject": "other-subject",
            "fingerprint": "bbbbbbbbbbbbbbbb",
            "details": {"error_message": "should be ignored"}
        }
    ]

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
        for event in sample_events:
            f.write(json.dumps(event) + "\n")
        input_path = Path(f.name)

    try:
        result = subprocess.run(
            [sys.executable, "entry.py", str(input_path)],
            capture_output=True,
            text=True,
            check=True
        )

        output = json.loads(result.stdout)

        assert output["summary"]["processed"] == 3, "Should process exactly 3 matching events"
        assert output["summary"]["retryable"] == 2, "Two events should be retryable"
        assert output["summary"]["fatal"] == 1, "One event should be fatal"
        assert output["batches"]["retryable"][0]["analysis"]["chunk_size"] == 5
        assert output["batches"]["fatal"][0]["analysis"]["action"] == "halt_and_escalate"

        print("Battery test PASSED")
        print(json.dumps(output, indent=2))

    finally:
        input_path.unlink()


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
    ("battery", lambda: run_battery())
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

