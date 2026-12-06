#!/usr/bin/env python3
"""Battery for repscan-arch-113-result-gate-check.

Follows promotion-pipeline battery protocol: one CASE line per test,
exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only when every
must case passes. Behaviour assertions are performed on real
invocations (not text snapshots of the entry point itself).
"""
import json
import subprocess
import sys
from pathlib import Path


def invoke_gate(metrics):
    """Invoke exactly as the manifest declares."""
    proc = subprocess.run(
        ["python3", "entry.py"],
        input=json.dumps(metrics),
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
        timeout=10,
    )
    return proc.stdout.strip(), proc.returncode


def case_pass():
    metrics = {
        "quality_score": 0.91,
        "error_rate": 0.021,
        "coverage": 0.94,
        "repetition_count": 124
    }
    out, rc = invoke_gate(metrics)
    if "GATE: PASS" in out and rc == 0:
        print("CASE gate_passes_on_good_metrics PASS must")
        return True
    print("CASE gate_passes_on_good_metrics FAIL must")
    return False


def case_fail():
    metrics = {
        "quality_score": 0.74,
        "error_rate": 0.083,
        "coverage": 0.61,
        "repetition_count": 87
    }
    out, rc = invoke_gate(metrics)
    if "GATE: FAIL" in out and rc == 1:
        print("CASE gate_fails_on_poor_metrics PASS must")
        return True
    print("CASE gate_fails_on_poor_metrics FAIL must")
    return False


def case_missing_data():
    metrics = {"quality_score": 0.89}
    out, rc = invoke_gate(metrics)
    if "GATE: FAIL" in out and "outside gate" in out and rc == 1:
        print("CASE handles_missing_data PASS must")
        return True
    print("CASE handles_missing_data FAIL must")
    return False


def case_invalid():
    out, rc = invoke_gate(["not", "a", "dict"])
    if "GATE: FAIL" in out and "input must be a JSON object" in out and rc == 1:
        print("CASE invalid_input PASS opt")
        return True
    print("CASE invalid_input FAIL opt")
    return False


if __name__ == "__main__":
    must_passed = 0
    must_total = 3

    if case_pass():
        must_passed += 1
    if case_fail():
        must_passed += 1
    if case_missing_data():
        must_passed += 1
    case_invalid()

    print(f"{must_passed}/{must_total} must cases passed")
    sys.exit(0 if must_passed == must_total else 1)
