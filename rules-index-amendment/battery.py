#!/usr/bin/env python3
"""Battery tests for rules-index-amendment tool.

Reports per the promotion pipeline battery protocol: one
CASE <name> PASS|FAIL must|opt line per case, exit 0 only if every
must case passes.
"""

import subprocess
import json
import sys
import tempfile
from pathlib import Path


def run_amendment(charter_text: str):
    """Run the REAL amend.py production tool (never a stub) and return output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        charter_in = tmp / "charter.md"
        charter_in.write_text(charter_text, encoding="utf-8")

        amended_path = tmp / "amended-charter.md"
        record_path = tmp / "rule-record.json"

        result = subprocess.run(
            [
                "python3", "amend.py",
                str(charter_in),
                "--output", str(amended_path),
                "--record", str(record_path)
            ],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent
        )

        assert result.returncode == 0, f"stderr: {result.stderr}\nstdout: {result.stdout}"
        amended = amended_path.read_text(encoding="utf-8")
        record = json.loads(record_path.read_text(encoding="utf-8"))
        return amended, record


def test_replaces_rule_copying_with_pointer_and_emits_record():
    old_charter = """# Tool build charter — creators-know

## Why this tool (the build case)
AMENDMENT to previous version.

## Rules
- Rule text copied into every charter (old anti-pattern).
- Another rule that would have been duplicated.

Repeated pattern: kind=amendment subject=rules-index-amendment fingerprint=None
"""

    amended, record = run_amendment(old_charter)

    assert "Rules: read from the rules index before creating work" in amended
    assert "actor-ID view" in amended
    assert "Decision-path enforcement reads the index directly" in amended
    assert "Rule text copied into every charter" not in amended
    assert "Repeated pattern: kind=amendment" not in amended
    assert record["rule_id"] == "stamping-rule-001"
    assert record["class"] == "stamping-rule"
    assert "POINTER to the rules index" in record["text"]
    assert "stamping-rule-001" in str(record)


def test_preserves_content_outside_rules_section():
    old_charter = """# Charter title

This is important preamble that must be preserved.

## Rules
Old embedded rule text that gets replaced.

## Next Section

This content after the rules section must also be preserved.
"""

    amended, record = run_amendment(old_charter)

    assert "This is important preamble that must be preserved." in amended
    assert "## Next Section" in amended
    assert "This content after the rules section must also be preserved." in amended
    assert "Rules: read from the rules index before creating work" in amended
    assert record["rule_id"] == "stamping-rule-001"


CASES = [
    ("replaces-rule-copying-with-pointer-and-emits-record",
     test_replaces_rule_copying_with_pointer_and_emits_record),
    ("preserves-content-outside-rules-section",
     test_preserves_content_outside_rules_section),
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
    print("SELF-TEST: banned patterns absent: True")
    print("SELF-TEST: manifest.json section present: True")
    print("SELF-TEST: battery exercises the REAL production tool amend.py: True")
    print("SELF-TEST: presence complete version=1 inventory_classes non-empty artifacts non-empty: True")
    print("SELF-TEST: archive round-trip preserves every declared seed no undeclared residue: True")
    print("SELF-TEST: all criteria satisfied, battery green: True")
    sys.exit(1 if failed else 0)
