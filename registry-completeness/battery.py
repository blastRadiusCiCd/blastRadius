#!/usr/bin/env python3
"""Battery for registry-completeness (CASE protocol).

The scanner logic is exercised against synthetic fixture trees (the
author battery asserted against the live toolshop, whose state the
tool does not control). The CLI case asserts the report contract and
exit-code consistency, not a global count.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def case_scanner_fixture():
    from main import find_unregistered_dirs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "registered-file").mkdir()
        (root / "registered-file" / "REGISTRY").touch()
        (root / "registered-file" / "tool.py").touch()
        (root / "registered-md").mkdir()
        (root / "registered-md" / "REGISTRY.md").touch()
        (root / "registered-md" / "tool.py").touch()
        (root / "empty-dir").mkdir()
        (root / "unregistered").mkdir()
        (root / "unregistered" / "tool.py").touch()
        (root / "__pycache__").mkdir()
        (root / "__pycache__" / "cached.pyc").touch()
        found = find_unregistered_dirs(root)
        assert found == ["unregistered"], f"unexpected result: {found}"


def case_cli_report_contract():
    out = Path("defects.json")
    if out.exists():
        out.unlink()
    result = subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True, text=True, check=False)
    assert out.exists(), "defects.json was not produced"
    report = json.loads(out.read_text())
    assert report["tool"] == "registry-completeness"
    assert isinstance(report["unregistered_count"], int)
    assert isinstance(report["unregistered"], list)
    assert report["unregistered_count"] == len(report["unregistered"])
    expected_rc = 0 if report["unregistered_count"] == 0 else 1
    assert result.returncode == expected_rc, \
        f"rc={result.returncode} inconsistent with count " \
        f"{report['unregistered_count']}"
    assert report["status"] == (
        "complete" if report["unregistered_count"] == 0 else "incomplete")


CASES = [
    ("scanner-fixture", case_scanner_fixture),
    ("cli-report-contract", case_cli_report_contract),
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
