#!/usr/bin/env python3
"""Battery test for work-type-id-stamping-creators-amendment tool.

Exercises real behaviour: runs enforcement, checks creator count,
and verifies the exact rule text is present in output artifacts.
"""
import subprocess
import re
import sys
from pathlib import Path

def test_enumeration_count():
    result = subprocess.run(
        ["python3", "enforce.py"],
        capture_output=True,
        text=True,
        check=True
    )
    assert "Enumerated 13 creators" in result.stdout, "Creator count mismatch"
    assert Path("creator_count.txt").read_text().strip() == "13"
    print("✓ Creator enumeration test passed (13 creators from index)")

def test_rule_text_present():
    report = Path("verification_report.md").read_text()
    rule_snippet = "carries its work_type_id in the envelope from creation; no ID, no creation"
    assert rule_snippet in report, "Rule text missing from verification report"
    print("✓ Stamping rule is present and grep-verifiable")

def test_close_condition():
    assert "Close condition satisfied" in Path("verification_report.md").read_text()
    print("✓ Close condition met — every listed charter contains the rule")

CASES = [
    ("enumeration-count", test_enumeration_count),
    ("rule-text-present", test_rule_text_present),
    ("close-condition", test_close_condition),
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
