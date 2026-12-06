#!/usr/bin/env python3
import sys
"""Battery test exercising real tool behaviour."""

import json
import subprocess
import tempfile
from pathlib import Path


def run_tool(input_data: dict) -> dict:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(input_data, f)
        tmp_path = Path(f.name)

    try:
        result = subprocess.run(
            [sys.executable, "entry.py", str(tmp_path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        return json.loads(result.stdout)
    finally:
        tmp_path.unlink()


def test_timeout_case():
    payload = {
        "workflow_run": {
            "id": 46319841506,
            "name": "CI Pipeline",
            "conclusion": "failure",
            "head_branch": "main",
            "head_sha": "a1b2c3d4",
            "repository": {"full_name": "acme/example"},
            "created_at": "2026-12-05T10:00:00Z",
            "updated_at": "2026-12-05T10:05:00Z",
            "error_message": "Job exceeded maximum execution time (timeout)"
        }
    }
    report = run_tool(payload)
    assert report["category"] == "timeout"
    assert "Increase job timeout" in report["recommendation"]
    assert report["run_id"] == 46319841506


def test_test_failure_case():
    payload = {
        "workflow_run": {
            "id": 46319808920,
            "name": "Test",
            "conclusion": "failure",
            "head_branch": "feature-x",
            "error_message": "5 failed, 23 passed",
            "repository": "acme/example"
        }
    }
    report = run_tool(payload)
    assert report["category"] == "test_failure"
    assert "Examine the failing test output" in report["recommendation"]


def test_unknown_case():
    payload = {"workflow_run": {"id": 46319781354, "conclusion": "failure", "name": "Deploy"}}
    report = run_tool(payload)
    assert report["category"] == "other"
    assert "Inspect the raw workflow logs" in report["recommendation"]


def main():
    test_timeout_case()
    test_test_failure_case()
    test_unknown_case()
    print("✓ All battery tests passed for repscan-git-workflow-run-failure")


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
    ("timeout_case", lambda: test_timeout_case()),
    ("test_failure_case", lambda: test_test_failure_case()),
    ("unknown_case", lambda: test_unknown_case()),
    ("main", lambda: main())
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

