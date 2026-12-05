#!/usr/bin/env python3
"""Battery test for routing-index-spec-authoring tool.

Exercises real behaviour: generates the spec and validates key content.
Reports per the promotion pipeline battery protocol: one
CASE <name> PASS|FAIL must|opt line per case, exit 0 only if every
must case passes.
"""
import subprocess
import sys
from pathlib import Path


def test_spec_generation():
    # Run the tool
    result = subprocess.run(["python3", "main.py"], capture_output=True, text=True, check=True)
    assert "Successfully authored" in result.stdout

    spec_path = Path("routing-index-spec.md")
    assert spec_path.exists(), "routing-index-spec.md was not generated"

    content = spec_path.read_text(encoding="utf-8")

    # Validate critical sections exist
    assert "# Routing Index System Specification" in content
    assert "Total Routing Index" in content
    assert "Work Type Index" in content
    assert "Function Index" in content
    assert "Rules Index" in content
    assert "Actor-ID Journalist View" in content
    assert "dispatch" in content
    assert "spec-writing" in content
    assert "no-fallback exclusion" in content
    assert "Charter Amendment 1" in content
    assert "This document is the canonical specification" in content


CASES = [
    ("spec-generation", test_spec_generation),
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
