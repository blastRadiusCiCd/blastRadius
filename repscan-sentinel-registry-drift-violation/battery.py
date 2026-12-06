#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-sentinel-registry-drift-violation."""
import subprocess
import json


def run_tool(input_text: str) -> dict:
    result = subprocess.run(
        ["python3", "entry.py"],
        input=input_text,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def test_positive_drift_violation() -> None:
    sample = """Sentinel Policy Check - FAILURE
Subject: sentinel-registry-drift-violation
Policy: registry-integrity.sentinel
Details: Expected digest sha256:7d2a1b3c but observed sha256:9f8e7d6c in container registry.
Clear drift between declared and live state.
"""
    output = run_tool(sample)
    assert output["is_registry_drift_violation"] is True
    assert output["severity"] == "HIGH"
    assert "reconcile" in output["recommended_action"].lower()
    assert output["fingerprint"] == "0b43b14ea879506e"
    print("✓ Positive drift violation case correctly classified")


def test_negative_case() -> None:
    sample = """All Sentinel policies passed successfully.
Deployment completed without registry drift.
"""
    output = run_tool(sample)
    assert output["is_registry_drift_violation"] is False
    assert output["severity"] == "INFO"
    print("✓ Negative case correctly classified")


def main() -> None:
    test_positive_drift_violation()
    test_negative_case()
    print("\nBattery test PASSED — tool behaves as specified.")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("positive-drift", lambda: (test_positive_drift_violation())),
    ("negative-case", lambda: (test_negative_case())),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
