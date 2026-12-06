#!/usr/bin/env python3
"""
Battery test exercising the real behaviour of repscan-git-workflow-run-success.
Uses only stdlib.
"""

import json
import subprocess
import sys
from pathlib import Path


def get_sample_payload() -> dict:
    return {
        "action": "completed",
        "workflow_run": {
            "id": 46320204834,
            "name": "CI",
            "run_number": 42,
            "run_attempt": 1,
            "status": "completed",
            "conclusion": "success",
            "head_branch": "main",
            "head_sha": "a1b2c3d4e5f6789012345678901234567890abcd",
            "html_url": "https://github.com/example-org/example-repo/actions/runs/46320204834",
            "created_at": "2026-12-05T10:00:00Z",
            "updated_at": "2026-12-05T10:05:23Z",
            "actor": {"login": "octocat"},
            "workflow_id": 123456,
            "repository": {"full_name": "example-org/example-repo"}
        },
        "repository": {"full_name": "example-org/example-repo"}
    }


def run_battery() -> None:
    sample = get_sample_payload()
    tool_root = Path(__file__).parent.absolute()

    try:
        result = subprocess.run(
            [sys.executable, str(tool_root / "entry.py")],
            input=json.dumps(sample).encode("utf-8"),
            capture_output=True,
            check=True,
            cwd=tool_root,
            timeout=10,
        )

        output = json.loads(result.stdout.decode("utf-8"))

        assert output["kind"] == "git-activity"
        assert output["subject"] == "git-workflow-run-success"
        assert output["repo"] == "example-org/example-repo"
        assert output["conclusion"] == "success"
        assert output["run_id"] == 46320204834
        assert output["fingerprint"].startswith("9a008b13-")
        assert output["tool"] == "repscan-git-workflow-run-success"
        assert "html_url" in output

        print("✓ Battery passed")
        print(f"  Subject   : {output['subject']}")
        print(f"  Repo      : {output['repo']}")
        print(f"  Run ID    : {output['run_id']}")
        print(f"  Fingerprint starts with : 9a008b13-")

    except subprocess.CalledProcessError as e:
        print("Battery failed (process error):", e.stderr.decode(), file=sys.stderr)
        sys.exit(1)
    except AssertionError as e:
        print("Battery assertion failed:", e, file=sys.stderr)
        print("Output received:", json.dumps(output, indent=2), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print("Battery error:", e, file=sys.stderr)
        sys.exit(1)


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

