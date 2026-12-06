#!/usr/bin/env python3
"""
Battery test for rules-index-compliance-audit.
Exercises real behaviour against the charter specification.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_audit_behavior():
    sample_transcript = [
        {
            "turn_id": "turn-20261204-001",
            "timestamp": "2026-12-04T17:54:12Z",
            "tool_calls": [{"tool": "read_file", "params": {"path": "~/indexes/rules-index.json"}}]
        },
        {
            "turn_id": "turn-20261204-002",
            "timestamp": "2026-12-04T17:55:03Z",
            "tool_calls": [{"tool": "web_search", "params": {"query": "example"}}]
        },
        {
            "turn_id": "turn-20261204-003",
            "timestamp": "2026-12-04T17:56:45Z",
            "tool_calls": []
        },
        {
            "turn_id": "turn-20261204-004",
            "timestamp": "2026-12-04T17:57:19Z",
            "tool_calls": [{"tool": "load_index", "params": {"file": "built-index.json"}}]
        }
    ]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        transcript_path = tmp_dir / "test-transcript.json"
        ledger_path = tmp_dir / "ledger.json"
        defects_path = tmp_dir / "defects.log"

        with open(transcript_path, "w", encoding="utf-8") as f:
            json.dump(sample_transcript, f, indent=2)

        result = subprocess.run(
            [
                sys.executable,
                "audit.py",
                "--transcript", str(transcript_path),
                "--ledger", str(ledger_path),
                "--defects", str(defects_path)
            ],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent
        )

        assert result.returncode == 0, f"Audit failed:\n{result.stderr}"

        with open(ledger_path, encoding="utf-8") as f:
            ledger = json.load(f)

        assert ledger["total_scored_turns"] == 3
        assert ledger["passes"] == 2
        assert ledger["compliance_percentage"] == 66.67

        # Check specific verdicts
        verdicts = {t["turn_id"]: t["verdict"] for t in ledger["turns"]}
        assert verdicts["turn-20261204-001"] == "PASS"
        assert verdicts["turn-20261204-002"] == "MISS"
        assert verdicts["turn-20261204-003"] == "OUT_OF_SCOPE"
        assert verdicts["turn-20261204-004"] == "PASS"

        with open(defects_path, encoding="utf-8") as f:
            defect_text = f.read()
        assert "turn-20261204-002" in defect_text
        assert "RULE-PHX-003" in defect_text
        assert "First tool action of turn was not a read of the rules index" in defect_text

CASES = [
    ("audit-behavior", test_audit_behavior),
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
