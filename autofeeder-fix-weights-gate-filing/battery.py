#!/usr/bin/env python3
"""Battery for autofeeder-fix-weights-gate-filing (CASE protocol).

Preserves the author battery's four AF-FIX-5 gate cases: competence below
threshold skips, above threshold passes, and both coordinator-only flags
skip with the phoenix-only reason.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "main.py"


def run_gate(input_data):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(input_data, f, indent=2)
        tmp_path = Path(f.name)
    try:
        result = subprocess.run(
            [sys.executable, str(ENTRY), str(tmp_path)],
            capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
        return json.loads(result.stdout)
    finally:
        tmp_path.unlink(missing_ok=True)


def make_case(input_data, expected_file, reason_contains):
    def _case():
        output = run_gate(input_data)
        assert output["should_file_to_grok"] == expected_file, \
            f"expected {expected_file}, got {output['should_file_to_grok']}"
        assert reason_contains in output["reason"].lower(), \
            f"reason did not contain '{reason_contains}'"
    return _case


CASES = [
    ("competence-below-threshold", make_case(
        {"weights_matrix": {"class_competence": 1.4}, "manifest": {"name": "low-comp-class"}},
        False, "< 2.0")),
    ("competence-above-threshold", make_case(
        {"weights_matrix": {"class_competence": 2.8}, "manifest": {"name": "high-comp-class"}},
        True, "passed")),
    ("phoenix-only", make_case(
        {"weights_matrix": {"class_competence": 4.5}, "manifest": {"name": "phoenix-class", "phoenix_only": True}},
        False, "phoenix-only")),
    ("phoenix-only-synonym", make_case(
        {"weights_matrix": {"class_competence": 3.1}, "manifest": {"name": "phoenix-class", "is_phoenix_only": True}},
        False, "phoenix-only")),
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
