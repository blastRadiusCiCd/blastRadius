#!/usr/bin/env python3
"""Battery for repscan-agent-world-sweep-diff (CASE protocol).

Preserves the author battery's four diff scenarios: identical snapshots
report no changes; primitive, nested-structural, and list changes each
report has_changes.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "entry.py"


def run_diff(before, after):
    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        (td / "before.json").write_text(json.dumps(before, indent=2))
        (td / "after.json").write_text(json.dumps(after, indent=2))
        result = subprocess.run(
            [sys.executable, str(ENTRY)], cwd=td,
            capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
        diff_path = td / "diff.json"
        assert diff_path.exists(), "diff.json was not created"
        diff_data = json.loads(diff_path.read_text())
        assert "summary" in diff_data, "missing summary"
        return diff_data


def make_case(before, after, expect_changes):
    def _case():
        diff_data = run_diff(before, after)
        assert diff_data["summary"]["has_changes"] is expect_changes, \
            f"expected has_changes={expect_changes}, got {diff_data['summary']['has_changes']}"
    return _case


CASES = [
    ("no-changes", make_case(
        {"world": {"agents": [1, 2], "status": "stable"}},
        {"world": {"agents": [1, 2], "status": "stable"}}, False)),
    ("value-change", make_case(
        {"status": "idle", "count": 5},
        {"status": "active", "count": 5}, True)),
    ("nested-structural-change", make_case(
        {"agents": {"a1": {"task": None, "state": "ready"}}},
        {"agents": {"a1": {"task": "t42", "state": "working"}, "a2": {"task": None}}}, True)),
    ("list-change", make_case(
        {"queue": ["a", "b"]},
        {"queue": ["a", "b", "c"]}, True)),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
