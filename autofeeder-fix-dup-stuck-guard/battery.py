#!/usr/bin/env python3
"""Battery exercising real behaviour of autofeeder-fix-dup-stuck-guard."""

import subprocess
import sys
import tempfile
import json
from datetime import datetime, timedelta
from pathlib import Path


def run_guard(state_dir: Path):
    result = subprocess.run(
        ["python3", "guard.py", str(state_dir)],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
        check=False
    )
    return result.returncode, result.stdout.strip()


def test_clean_case():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = Path(tmp)
        jobs = [
            {
                "id": "job1",
                "content_hash": "abc123",
                "started_at": (datetime.utcnow() - timedelta(hours=1)).isoformat() + "Z"
            },
            {
                "id": "job2",
                "content_hash": "def456",
                "started_at": (datetime.utcnow() - timedelta(hours=2)).isoformat() + "Z"
            }
        ]
        (state_dir / "jobs.json").write_text(json.dumps(jobs))

        code, output = run_guard(state_dir)
        assert code == 0, f"Expected clean (0), got {code}"
        assert "OK: Autofeeder guard passed" in output
        print("✓ Clean case passed")


def test_duplicate_case():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = Path(tmp)
        jobs = [
            {
                "id": "job1",
                "content_hash": "abc123",
                "started_at": (datetime.utcnow() - timedelta(hours=1)).isoformat() + "Z"
            },
            {
                "id": "job2",
                "content_hash": "abc123",
                "started_at": (datetime.utcnow() - timedelta(hours=2)).isoformat() + "Z"
            }
        ]
        (state_dir / "jobs.json").write_text(json.dumps(jobs))

        code, output = run_guard(state_dir)
        assert code == 1, f"Expected violation (1), got {code}"
        assert "Duplicate content-hash" in output
        assert "S12: AUTOFEEDER GUARD VIOLATION" in output
        print("✓ Duplicate detection passed")


def test_stuck_case():
    with tempfile.TemporaryDirectory() as tmp:
        state_dir = Path(tmp)
        jobs = [{
            "id": "stuckjob",
            "content_hash": "xyz999",
            "started_at": (datetime.utcnow() - timedelta(hours=5)).isoformat() + "Z"
        }]
        (state_dir / "jobs.json").write_text(json.dumps(jobs))

        code, output = run_guard(state_dir)
        assert code == 1, f"Expected violation (1), got {code}"
        assert "stuck for" in output.lower()
        assert "S12: AUTOFEEDER GUARD VIOLATION" in output
        print("✓ Stuck-job detection passed")

CASES = [("clean-case", test_clean_case), ("duplicate-case", test_duplicate_case), ("stuck-case", test_stuck_case)]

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
