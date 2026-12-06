#!/usr/bin/env python3
import sys
"""Battery of tests exercising the real behaviour of the tool."""
import unittest
import json
import subprocess
from pathlib import Path


class TestRepscanGitJobRunnerWorkflowRun(unittest.TestCase):
    """Exercises the normalization logic that replaces the 18 prior manual passes."""

    def test_end_to_end_via_subprocess(self):
        sample = {
            "action": "completed",
            "workflow_run": {
                "id": 46320204834,
                "name": "Job Runner",
                "status": "completed",
                "conclusion": "success",
                "actor": {"login": "octocat"},
                "repository": {"full_name": "toolshop/toolshop-backlog"},
                "head_branch": "main",
                "created_at": "2026-12-05T10:00:00Z",
                "updated_at": "2026-12-05T10:05:00Z",
                "run_attempt": 1
            }
        }

        proc = subprocess.run(
            [sys.executable, "main.py"],
            input=json.dumps(sample),
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent,
            check=False,
        )

        self.assertEqual(
            proc.returncode, 0, f"Process failed: {proc.stderr}"
        )
        record = json.loads(proc.stdout)

        self.assertEqual(record["kind"], "git-activity")
        self.assertEqual(record["subject"], "job-runner-workflow-run")
        self.assertEqual(record["fingerprint"], "9cf6e7905810213c")
        self.assertEqual(record["repo_full_name"], "toolshop/toolshop-backlog")
        self.assertEqual(record["workflow_name"], "Job Runner")
        self.assertEqual(record["run_id"], 46320204834)
        self.assertEqual(record["actor_login"], "octocat")
        self.assertIn("processed_at", record)
        self.assertIn("replaces", record)

    def test_normalize_bare_object(self):
        from main import normalize_workflow_run

        bare = {
            "id": 999999,
            "name": "Self-Hosted Runner Workflow",
            "status": "queued",
            "conclusion": None,
            "head_branch": "feature/test",
            "repository": {"full_name": "example/repo"}
        }

        record = normalize_workflow_run(bare)
        self.assertEqual(record["run_id"], 999999)
        self.assertEqual(record["workflow_name"], "Self-Hosted Runner Workflow")
        self.assertEqual(record["status"], "queued")
        self.assertEqual(record["head_branch"], "feature/test")
        self.assertNotIn("conclusion", record)  # should be stripped when None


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
    ("end_to_end_via_subprocess", lambda: _r2_unittest(TestRepscanGitJobRunnerWorkflowRun, 'test_end_to_end_via_subprocess')),
    ("normalize_bare_object", lambda: _r2_unittest(TestRepscanGitJobRunnerWorkflowRun, 'test_normalize_bare_object'))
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

