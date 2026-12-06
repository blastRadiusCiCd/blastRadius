#!/usr/bin/env python3
"""Battery for repscan-courier-failover-scan (CASE protocol).

Exercises the business logic that replaced the 430 manual passes.
"""

import json
import subprocess
import sys
from pathlib import Path

from courier_failover_scan import (
    load_mock_metrics,
    should_failover,
    generate_recommendation,
)


def case_business_rules():
    test_cases = [
        ({"error_rate": 0.45, "reliability_score": 0.9, "avg_latency_ms": 800}, True),
        ({"error_rate": 0.05, "reliability_score": 0.42, "avg_latency_ms": 1200}, True),
        ({"error_rate": 0.05, "reliability_score": 0.95, "avg_latency_ms": 7200}, True),
        ({"error_rate": 0.03, "reliability_score": 0.97, "avg_latency_ms": 450}, False),
    ]
    for metrics, expected in test_cases:
        result = should_failover(metrics)
        assert result == expected, \
            f"should_failover({metrics}) returned {result}, expected {expected}"


def case_recommendation_generation():
    metrics = load_mock_metrics()
    assert metrics, "load_mock_metrics returned nothing"
    for m in metrics:
        rec = generate_recommendation(m)
        if rec:
            assert rec["action"] == "initiate_failover"
            assert len(rec["reason"]) > 0
            assert rec["confidence"] >= 0.75
            assert "target" in rec


def case_end_to_end():
    output_file = Path("failover_candidates.json")
    if output_file.exists():
        output_file.unlink()
    result = subprocess.run(
        [sys.executable, "courier_failover_scan.py"],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
    assert output_file.exists(), "failover_candidates.json was not created"
    report = json.loads(output_file.read_text())
    assert "scan_timestamp" in report
    assert "failover_recommendations" in report
    assert isinstance(report["failover_recommendations"], list)
    assert "summary" in report


CASES = [
    ("business-rules", case_business_rules),
    ("recommendation-generation", case_recommendation_generation),
    ("end-to-end", case_end_to_end),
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
