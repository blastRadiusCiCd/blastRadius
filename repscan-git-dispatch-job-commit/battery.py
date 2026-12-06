#!/usr/bin/env python3
import sys
"""Battery test exercising real behaviour of repscan-git-dispatch-job-commit."""
import json
import subprocess
import tempfile
from pathlib import Path


def test_real_behaviour() -> None:
    sample_event = {
        "timestamp": "2026-12-05T10:23:45Z",
        "repository": {
            "full_name": "example-org/example-repo"
        },
        "workflow_run": {
            "head_sha": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0",
            "head_commit": {
                "id": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0",
                "message": "feat: implement dispatch job commit handler"
            }
        },
        "sender": {
            "login": "octocat"
        },
        "action": "completed"
    }

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        input_path = tmp_path / "raw-event.json"
        output_path = tmp_path / "normalized.json"

        input_path.write_text(json.dumps(sample_event, indent=2))

        result = subprocess.run(
            [
                sys.executable, "main.py",
                "--input", str(input_path),
                "--output", str(output_path)
            ],
            capture_output=True,
            text=True,
            check=True
        )

        assert output_path.exists(), "Output file was not created"
        data = json.loads(output_path.read_text())

        assert data["kind"] == "git-activity"
        assert data["subject"] == "git-dispatch-job-commit"
        assert data["fingerprint"] == "021ca2d7c7c749a9"
        assert data["repo"] == "example-org/example-repo"
        assert data["commit_sha"].startswith("a1b2c3d4")
        assert "dispatch job commit handler" in data["commit_message"]
        assert data["actor"] == "octocat"

        print("Battery test PASSED")
        print(f"Normalized record contains fingerprint: {data['fingerprint']}")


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
    ("real_behaviour", lambda: test_real_behaviour())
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

