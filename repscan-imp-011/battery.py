#!/usr/bin/env python3
"""Battery for repscan-imp-011 (CASE protocol).

Preserves the author battery's end-to-end assertions; runs the entry in
a temp cwd (the tool reads input.txt and writes output.md/scan.json in
its cwd).
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def run_tool(tmp, input_text):
    (tmp / "input.txt").write_text(input_text, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(HERE / "repscan.py")],
        capture_output=True, text=True, cwd=tmp, check=False)
    assert result.returncode == 0, f"repscan.py failed:\n{result.stderr}"
    return result


def case_end_to_end():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        run_tool(tmp, "Test payload for repetition scanner. "
                      "Pattern fingerprint 848e06753eb81b9e.")
        assert (tmp / "output.md").exists(), "output.md not created"
        assert (tmp / "scan.json").exists(), "scan.json not created"
        output_text = (tmp / "output.md").read_text(encoding="utf-8")
        assert "repscan-imp-011" in output_text
        assert "848e06753eb81b9e" in output_text
        assert "Deterministic output generated" in output_text
        scan_data = json.loads((tmp / "scan.json").read_text(encoding="utf-8"))
        assert scan_data["fingerprint"] == "848e06753eb81b9e"
        assert scan_data["pattern"] == "imp-011"
        assert scan_data["replaces_passes"] == 3
        assert scan_data["input_length"] > 10


def case_input_length_tracked():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        run_tool(tmp, "abc")
        scan_data = json.loads((tmp / "scan.json").read_text(encoding="utf-8"))
        assert scan_data["input_length"] == 3, scan_data


CASES = [
    ("end-to-end", case_end_to_end),
    ("input-length-tracked", case_input_length_tracked),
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
