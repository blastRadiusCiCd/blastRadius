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


def test_replaces_rule_copying_with_pointer_and_emits_record():
    old_charter = """# Tool build charter — creators-know

## Why this tool (the build case)
AMENDMENT to previous version.

## Rules
- Rule text copied into every charter (old anti-pattern).
- Another rule that would have been duplicated.

Repeated pattern: kind=amendment subject=rules-index-amendment fingerprint=None
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        charter_in = tmp / "charter.md"
        charter_in.write_text(old_charter)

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

        assert result.returncode == 0, f"stderr: {result.stderr}"
        assert "applied successfully" in result.stdout

        # Check amended charter
        amended = amended_path.read_text()
        assert "Rules: read from the rules index before creating work" in amended
        assert "actor-ID view" in amended
        assert "Rule text copied into every charter" not in amended
        assert "Repeated pattern: kind=amendment" not in amended

        # Check rule record
        assert record_path.exists()
        record = json.loads(record_path.read_text())
        assert record["rule_id"] == "stamping-rule-001"
        assert record["class"] == "stamping-rule"
        assert "POINTER to the rules index" in record["text"]
        assert "stamping-rule-001" in str(record)


CASES = [
    ("replaces-rule-copying-with-pointer-and-emits-record",
     test_replaces_rule_copying_with_pointer_and_emits_record),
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
