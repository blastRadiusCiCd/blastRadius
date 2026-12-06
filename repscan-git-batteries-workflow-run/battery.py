#!/usr/bin/env python3
"""Battery for repscan-git-batteries-workflow-run (CASE protocol)."""
import json, subprocess, sys, tempfile
from pathlib import Path

def _run(payload):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(payload, f); p = Path(f.name)
    try:
        r = subprocess.run(["bash", "entry.sh", str(p)], capture_output=True, text=True, check=True, timeout=30)
        return json.loads(r.stdout)
    finally:
        p.unlink()

def case_success_run_normalizes_green():
    out = _run({"workflow_run": {"id": 46320204827, "name": "CI", "head_branch": "main", "status": "completed", "conclusion": "success", "created_at": "2026-12-05T10:23:15Z", "updated_at": "2026-12-05T10:28:42Z", "run_number": 1842, "event": "push"}})
    assert out["tool"] == "repscan-git-batteries-workflow-run"
    assert out["fingerprint"] == "6cc291a473359469"
    assert out["repository"] == "git-batteries"
    assert out["run_id"] == 46320204827
    assert out["outcome"] == "green"
    assert out["normalized"] is True

def case_failure_run_normalizes_red():
    out = _run({"workflow_run": {"id": 123, "name": "CI", "head_branch": "dev", "status": "completed", "conclusion": "failure", "run_number": 7, "event": "push"}})
    assert out["outcome"] == "red"
    assert out["run_id"] == 123

CASES = [("success-run-green", case_success_run_normalizes_green), ("failure-run-red", case_failure_run_normalizes_red)]

if __name__ == "__main__":
    failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as e:
            failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if failed else 0)
