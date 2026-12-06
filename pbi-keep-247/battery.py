#!/usr/bin/env python3
"""Battery for pbi-keep-247 (CASE protocol)."""

import subprocess
import sys
from pathlib import Path


def generate():
    output_file = Path("time_intelligence_library.md")
    if output_file.exists():
        output_file.unlink()
    result = subprocess.run(
        [sys.executable, "generate_time_intel.py"],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
    assert output_file.exists(), "time_intelligence_library.md was not generated"
    return output_file.read_text(encoding="utf-8")


def case_library_generated():
    content = generate()
    assert "# Time Intelligence Template Library" in content, \
        "Missing expected header"
    assert "Jewel-SPEC-247" in content, "Missing spec reference"


def case_library_measures():
    content = generate()
    assert "Sales YoY %" in content, "Missing YoY measure"
    assert "DATESYTD" in content, "Missing YTD pattern"


CASES = [
    ("library-generated", case_library_generated),
    ("library-measures", case_library_measures),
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
