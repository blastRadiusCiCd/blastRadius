#!/usr/bin/env python3
"""Battery for acl-aql-default-nonhuman-supplement (CASE protocol).

Preserves the author battery's assertions: machine-consumed prose sources
convert, human-needed prose is retained, AQL sources are already compliant,
summary counts and the applied marker are produced.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "main.py"

INVENTORY = {
    "sources": [
        {"name": "view_builder.py", "format": "prose", "consumed_by": "machine", "human_needed": False, "note": "Track B"},
        {"name": "fingerprint_gate_scope.json", "format": "prose", "consumed_by": "machine", "human_needed": False, "note": "Track A"},
        {"name": "user_facing_report.md", "format": "prose", "consumed_by": "human", "human_needed": True},
        {"name": "already_aql.aql", "format": "aql", "consumed_by": "machine", "human_needed": False},
    ]
}


def run_tool():
    tmp = tempfile.mkdtemp(prefix="acl-aql-battery-")
    inv = Path(tmp) / "test_inventory.json"
    inv.write_text(json.dumps(INVENTORY, indent=2))
    result = subprocess.run(
        [sys.executable, str(ENTRY), str(inv)],
        capture_output=True, text=True, cwd=tmp, timeout=60)
    assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
    assert "applied" in result.stdout, "Tool did not report successful application"
    report_path = Path(tmp) / "disposition_report.json"
    assert report_path.exists(), "disposition_report.json was not produced"
    return tmp, json.loads(report_path.read_text())


def case_dispositions():
    _, report = run_tool()
    assert report["tool"] == "acl-aql-default-nonhuman-supplement"
    assert len(report["dispositions"]) == 4
    d = {x["source"]: x for x in report["dispositions"]}
    assert d["view_builder.py"]["disposition"] == "convert"
    assert d["fingerprint_gate_scope.json"]["disposition"] == "convert"
    assert d["user_facing_report.md"]["disposition"] == "retained_as_prose"
    assert d["already_aql.aql"]["disposition"] == "already_compliant"


def case_summary_and_marker():
    tmp, report = run_tool()
    assert report["summary"]["converted_to_acl_aql"] == 2
    assert report["summary"]["retained_as_prose"] == 1
    assert report["summary"]["already_compliant"] == 1
    assert (Path(tmp) / "supplement_applied.marker").exists()


CASES = [
    ("dispositions", case_dispositions),
    ("summary-and-marker", case_summary_and_marker),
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
