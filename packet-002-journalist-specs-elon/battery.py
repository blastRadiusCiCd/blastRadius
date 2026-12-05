#!/usr/bin/env python3
"""Battery test for packet-002-journalist-specs-elon tool.

Exercises real behaviour: specification generation, content correctness,
and presence of flagged open decision for G2.
"""

import subprocess
import sys
from pathlib import Path

EXPECTED_FILES = {
    "g2-aql-state-producer.spec.md",
    "g3-dead-index-registration.spec.md",
    "g4-holds-register.spec.md",
    "g5-pen-expiry-source.spec.md"
}


def run_entry() -> None:
    result = subprocess.run(
        ["python3", "entry.py"],
        capture_output=True,
        text=True,
        check=False
    )
    assert result.returncode == 0, f"entry.py returned non-zero:\n{result.stderr}"


def test_entry_runs() -> None:
    run_entry()


def test_generates_all_four_specs() -> None:
    run_entry()
    out_dir = Path("output")
    generated = {f.name for f in out_dir.iterdir() if f.is_file()}
    assert EXPECTED_FILES.issubset(generated), \
        f"Missing expected spec files. Expected: {EXPECTED_FILES} Found: {generated}"


def test_g2_flagged_open_decision() -> None:
    run_entry()
    g2_content = Path("output/g2-aql-state-producer.spec.md").read_text()
    assert "Open Decision (flagged per charter)" in g2_content, \
        "G2 does not contain the required flagged open decision"


def test_g2_proposed_contract() -> None:
    run_entry()
    g2_content = Path("output/g2-aql-state-producer.spec.md").read_text()
    assert "Proposed concrete emission contract" in g2_content, \
        "G2 does not contain the proposed definition"


CASES = [
    ("entry-runs", test_entry_runs),
    ("generates-all-four-specs", test_generates_all_four_specs),
    ("g2-flagged-open-decision", test_g2_flagged_open_decision),
    ("g2-proposed-contract", test_g2_proposed_contract),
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
