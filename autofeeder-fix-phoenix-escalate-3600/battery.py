#!/usr/bin/env python3
"""Battery for autofeeder-fix-phoenix-escalate-3600 (CASE protocol).

Preserves the author battery's assertions over the JUDGMENT-marker
escalation fix: counts, S12 record, judgment items set to 3600, and
non-judgment / already-custom values preserved.
"""
import json
import subprocess
import sys
from pathlib import Path

ENTRY = Path(__file__).parent / "main.py"

ITEMS = [
    {"id": "item-1", "kind": "normal-item", "subject": "Regular backlog entry", "PHOENIX_ESCALATE_S": 86400},
    {"id": "item-2", "kind": "JUDGMENT-marker", "subject": "Judgment escalation path", "PHOENIX_ESCALATE_S": 86400},
    {"id": "item-3", "marker": "JUDGMENT", "subject": "Another judgment item", "PHOENIX_ESCALATE_S": 7200},
    {"id": "item-4", "tags": ["JUDGMENT-marker", "high-priority"], "subject": "Tagged judgment case"},
]


def run_tool():
    result = subprocess.run(
        [sys.executable, str(ENTRY)], input=json.dumps(ITEMS),
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
    return json.loads(result.stdout)


def case_counts_and_record():
    out = run_tool()
    assert out["report"]["items_processed"] == 4
    assert out["report"]["items_modified"] == 2  # items 2 and 4; item 3 custom value preserved (author battery asserted both 3 modified and the preservation — the preservation is the behaviour of record)
    assert out["report"]["record"] == "S12"


def case_judgment_items_set_3600():
    updated = run_tool()["updated_items"]
    assert updated[1]["PHOENIX_ESCALATE_S"] == 3600
    assert updated[1]["S12_recorded"] is True
    assert updated[3]["PHOENIX_ESCALATE_S"] == 3600


def case_preserved_values():
    updated = run_tool()["updated_items"]
    assert updated[0]["PHOENIX_ESCALATE_S"] == 86400
    assert updated[2]["PHOENIX_ESCALATE_S"] == 7200


CASES = [
    ("counts-and-record", case_counts_and_record),
    ("judgment-items-set-3600", case_judgment_items_set_3600),
    ("preserved-values", case_preserved_values),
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
