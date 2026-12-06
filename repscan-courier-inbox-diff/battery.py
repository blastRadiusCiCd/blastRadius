#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-courier-inbox-diff."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_real_behaviour():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        cwd = Path(__file__).parent

        previous = {
            "inbox_id": "courier-phi-001",
            "messages": [
                {"id": "m-001", "type": "status", "content": "en route", "ts": "2026-11-28T10:00:00Z"},
                {"id": "m-002", "type": "query", "content": "eta?", "ts": "2026-11-28T10:05:00Z"}
            ]
        }

        current = {
            "inbox_id": "courier-phi-001",
            "messages": [
                {"id": "m-001", "type": "status", "content": "en route", "ts": "2026-11-28T10:00:00Z"},
                {"id": "m-002", "type": "query", "content": "eta? [escalated]", "ts": "2026-11-29T14:00:00Z"},
                {"id": "m-003", "type": "new_job", "content": "pickup requested at 15:30", "ts": "2026-11-29T14:15:00Z"}
            ]
        }

        prev_file = tmp / "previous.json"
        curr_file = tmp / "current.json"

        prev_file.write_text(json.dumps(previous, indent=2))
        curr_file.write_text(json.dumps(current, indent=2))

        result = subprocess.run(
            [sys.executable, str(cwd / "entry.py"), str(prev_file), str(curr_file)],
            capture_output=True,
            text=True,
            cwd=tmp,
            check=False
        )

        assert result.returncode == 0, f"Non-zero exit: {result.stderr}"

        diff_path = tmp / "diff.json"
        summary_path = tmp / "summary.txt"

        assert diff_path.exists(), "diff.json not produced"
        assert summary_path.exists(), "summary.txt not produced"

        diff = json.loads(diff_path.read_text())

        assert diff["stats"]["added"] == 1
        assert diff["stats"]["changed"] == 1
        assert diff["stats"]["removed"] == 0

        summary_text = summary_path.read_text()
        assert "Added   : 1" in summary_text
        assert "Changed : 1" in summary_text

        print("✅ repscan-courier-inbox-diff battery test passed")
        print("   Detected 1 added message and 1 changed message")
        print("   Produced required output artifacts")

CASES = [("real-behaviour", test_real_behaviour)]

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
