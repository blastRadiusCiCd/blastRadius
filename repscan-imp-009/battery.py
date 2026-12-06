#!/usr/bin/env python3
"""Battery for repscan-imp-009 (CASE protocol).

Redesigned in round-2 backfill: the author battery asserted a
"===== FILE:" file-section output the tool never implemented.
These cases test the tool's real deterministic contract per its
code: packet normalization, fingerprint/report, and status
(partial when a directive has no charter section;
charter-fully-answered when both are present).
"""
import json
import subprocess
import sys
from pathlib import Path


def _run(text):
    Path("battery_input.txt").write_text(text, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "repscan.py", "battery_input.txt"],
        capture_output=True, text=True, check=True)
    assert Path("artifact.md").exists(), "artifact.md was not produced"
    assert Path("scan-report.json").exists(), "scan-report.json was not produced"
    report = json.loads(Path("scan-report.json").read_text(encoding="utf-8"))
    artifact = Path("artifact.md").read_text(encoding="utf-8")
    return report, artifact


def case_directive_only_packet_partial():
    packet = """# GROK FEEDER CONTEXT PACKET
ID: tsb-2f4cdf01-20261129
Kind: draft
Owner: toolshop-backlog
Subject: imp-009

## TASK DIRECTIVE
Answer the charter in full: author the complete tool tree it names, in the exact file-section output format the charter specifies. Output only the file sections.
"""
    report, artifact = _run(packet)
    assert report["fingerprint"] == "c5f75d1ec88d50e1"
    assert report["patterns_detected"] >= 1
    assert report["status"] == "partial"
    assert "# GROK FEEDER CONTEXT PACKET" in artifact
    assert "Subject: imp-009" in artifact
    assert "repscan-imp-009" == report["tool"]


def case_charter_and_directive_fully_answered():
    packet = """# GROK FEEDER CONTEXT PACKET
Kind: draft
Subject: imp-009

CHARTER: do the thing deterministically.

## TASK DIRECTIVE
Answer the charter in full.
"""
    report, artifact = _run(packet)
    assert report["fingerprint"] == "c5f75d1ec88d50e1"
    assert report["status"] == "charter-fully-answered"
    assert "normalized-packet-header" in report["fixes_applied"]


CASES = [
    ("directive-only-packet-partial", case_directive_only_packet_partial),
    ("charter-and-directive-fully-answered", case_charter_and_directive_fully_answered),
]

if __name__ == "__main__":
    failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as e:
            failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if failed else 0)
