#!/usr/bin/env python3
"""Battery for autofeeder-fix-offload-parser (CASE protocol).

Preserves the author battery's two paths: a fully structured packet parses
with zero unparsed items, and unstructured trailing text is routed to a
judgment artifact with the full tier trail and S12 record.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "fix_offload_parser.py"

CLEAN = """# GROK FEEDER CONTEXT PACKET
ID: tsb-test-0001
Kind: draft
Owner: toolshop-backlog

================================================================================

## MANDATORY CONTEXT

Rules that bind every pass.

## TASK DIRECTIVE
=== TEST DIRECTIVE ===
Parse this input correctly.

## SUBJECT

>>> FILE: example.md
# Test content
This should be fully parsed.
<<< END FILE
"""

RESIDUAL = """# GROK FEEDER CONTEXT PACKET
ID: tsb-test-0002

## MANDATORY CONTEXT

Rules.

## SUBJECT

>>> FILE: good.md
Clean content.
<<< END FILE

This trailing text has no structural marker and must become a judgment.
"""


def run_parser(sample):
    tmp = tempfile.mkdtemp(prefix="offload-battery-")
    result = subprocess.run(
        [sys.executable, str(ENTRY)], input=sample, text=True,
        capture_output=True, cwd=tmp, timeout=60)
    return Path(tmp), result


def case_zero_unparsed():
    tmp, result = run_parser(CLEAN)
    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
    assert (tmp / "structured.json").exists()
    assert (tmp / "judgments.md").exists()
    data = json.loads((tmp / "structured.json").read_text(encoding="utf-8"))
    assert data["header"]["ID"] == "tsb-test-0001"
    assert "example.md" in data["subject_files"]
    assert "This should be fully parsed." in data["subject_files"]["example.md"]
    assert len(data["unparsed"]) == 0
    assert len(data["judgments"]) == 0
    judgment_text = (tmp / "judgments.md").read_text(encoding="utf-8")
    assert "zero unparsed items" in judgment_text.lower()


def case_unparsed_route_to_judgment():
    tmp, _ = run_parser(RESIDUAL)
    data = json.loads((tmp / "structured.json").read_text(encoding="utf-8"))
    assert len(data["unparsed"]) > 0
    assert len(data["judgments"]) == 1
    assert "full tier trail" in data["judgments"][0].lower()
    assert "S12" in data["judgments"][0]


CASES = [
    ("zero-unparsed", case_zero_unparsed),
    ("unparsed-route-to-judgment", case_unparsed_route_to_judgment),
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
