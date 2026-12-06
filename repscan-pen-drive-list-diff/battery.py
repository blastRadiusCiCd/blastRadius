#!/usr/bin/env python3
"""Battery for repscan-pen-drive-list-diff (CASE protocol).

Preserves the author battery's diff assertions (the author battery
crashed on subprocess.TemporaryDirectory, which does not exist; this
rewrite uses tempfile).
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent

PREV = """DCIM/
DCIM/100MEDIA/IMG_0001.JPG
DCIM/100MEDIA/IMG_0002.JPG
notes.txt
private/secret.db
"""

CURR = """DCIM/
DCIM/100MEDIA/IMG_0002.JPG
DCIM/100MEDIA/IMG_0003.JPG
new_report.pdf
private/secret.db
vacation/IMG_0004.JPG
"""


def run_tool(tmp, prev, curr):
    (tmp / "previous.list").write_text(prev)
    (tmp / "current.list").write_text(curr)
    (tmp / "main.py").write_text((HERE / "main.py").read_text())
    result = subprocess.run(
        [sys.executable, "main.py"], cwd=tmp,
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"tool failed: {result.stderr}"
    return result


def case_diff_counts_and_members():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run_tool(tmp, PREV, CURR)
        assert (tmp / "diff.json").exists(), "diff.json was not produced"
        assert (tmp / "summary.txt").exists(), "summary.txt was not produced"
        data = json.loads((tmp / "diff.json").read_text())
        assert data["stats"]["previous_count"] == 5
        assert data["stats"]["current_count"] == 6
        assert data["stats"]["added_count"] == 3
        assert data["stats"]["removed_count"] == 2
        assert "DCIM/100MEDIA/IMG_0003.JPG" in data["added"]
        assert "notes.txt" in data["removed"]


def case_identical_lists_empty_diff():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run_tool(tmp, PREV, PREV)
        data = json.loads((tmp / "diff.json").read_text())
        assert data["added"] == [] and data["removed"] == []
        assert data["stats"]["added_count"] == 0
        assert data["stats"]["removed_count"] == 0


def case_missing_input_fails():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "main.py").write_text((HERE / "main.py").read_text())
        result = subprocess.run(
            [sys.executable, "main.py"], cwd=tmp,
            capture_output=True, text=True, check=False)
        assert result.returncode != 0, "missing previous.list must exit nonzero"


CASES = [
    ("diff-counts-and-members", case_diff_counts_and_members),
    ("identical-lists-empty-diff", case_identical_lists_empty_diff),
    ("missing-input-fails", case_missing_input_fails),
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
