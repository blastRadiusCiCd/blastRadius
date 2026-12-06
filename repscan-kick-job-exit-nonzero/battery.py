#!/usr/bin/env python3
import sys
"""
Battery test exercising real behaviour of repscan-kick-job-exit-nonzero.
"""

import subprocess
import tempfile
import os
from pathlib import Path


def run_with(log: str, job_id: str = "test-job-001", exit_code: int = 1) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        tool_root = Path(__file__).parent
        input_log = Path(tmp) / "input.log"
        input_log.write_text(log)

        env = os.environ.copy()
        result = subprocess.run(
            ["sh", str(tool_root / "entry.sh"), job_id, str(exit_code), log],
            cwd=tool_root,
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )

        output = {}
        output_path = tool_root / "output.json"
        if output_path.exists():
            import json as _json
            output = _json.loads(output_path.read_text())
            output_path.unlink()

        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "output": output,
        }


def test_oom():
    log = "memory allocation failed\nOOM killer invoked\nprocess killed by signal 9"
    res = run_with(log, "job-oom-777", 137)
    assert res["returncode"] == 0
    assert "Out-of-memory" in res["output"]["finding"]
    assert res["output"]["severity"] == "high"
    print("✓ OOM test passed")


def test_network_failure():
    log = "Error: connection refused to db.example.com:5432\nTraceback: ..."
    res = run_with(log, "job-net-888", 1)
    assert res["returncode"] == 0
    assert "Network or dependency unreachable" in res["output"]["finding"]
    assert res["output"]["severity"] == "high"
    print("✓ Network failure test passed")


def test_generic_crash():
    log = "panic: runtime error: index out of range"
    res = run_with(log, "job-panic-999", 2)
    assert res["returncode"] == 0
    assert "Application-level crash" in res["output"]["finding"]
    assert res["output"]["severity"] == "high"
    print("✓ Generic crash test passed")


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
    ("oom", lambda: test_oom()),
    ("network_failure", lambda: test_network_failure()),
    ("generic_crash", lambda: test_generic_crash())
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

