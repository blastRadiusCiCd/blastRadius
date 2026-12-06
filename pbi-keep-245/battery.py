#!/usr/bin/env python3
"""Test battery for pbi-keep-245.

Exercises the real behaviour of the tool against both passing and
failing reconciliation cases.
"""

import json
import subprocess
import sys
from pathlib import Path


def write_test_data(pre: dict, post: dict) -> None:
    with open("pre_aggregates.json", "w", encoding="utf-8") as f:
        json.dump(pre, f, indent=2)
    with open("post_aggregates.json", "w", encoding="utf-8") as f:
        json.dump(post, f, indent=2)


def run_tool() -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True,
        text=True,
        check=False
    )


def test_perfect_match() -> None:
    pre = {
        "total_sales": 12456789,
        "order_count": 98765,
        "avg_order_value": 126.13,
        "distinct_customers": 45231,
        "total_margin": 3456789
    }
    post = pre.copy()

    write_test_data(pre, post)
    result = run_tool()

    assert result.returncode == 0, f"Expected success, got {result.returncode}"

    with open("reconciliation_report.json", encoding="utf-8") as f:
        report = json.load(f)

    assert report["reconciled"] is True
    assert len(report["mismatches"]) == 0
    assert len(report["missing_in_post"]) == 0
    assert len(report["extra_in_post"]) == 0
    print("✓ Perfect match test passed")


def test_collateral_damage() -> None:
    pre = {
        "total_sales": 12456789,
        "order_count": 98765,
        "avg_order_value": 126.13
    }
    post = {
        "total_sales": 12456789,
        "order_count": 98765,
        "avg_order_value": 126.14,   # drift
        "new_metric": 999
    }

    write_test_data(pre, post)
    result = run_tool()

    assert result.returncode != 0, "Expected failure on collateral damage"

    with open("reconciliation_report.json", encoding="utf-8") as f:
        report = json.load(f)

    assert report["reconciled"] is False
    assert len(report["mismatches"]) == 1
    assert len(report["extra_in_post"]) == 1
    print("✓ Collateral damage detection test passed")


def test_missing_key() -> None:
    pre = {"total_sales": 1000, "order_count": 100}
    post = {"total_sales": 1000}

    write_test_data(pre, post)
    result = run_tool()

    assert result.returncode != 0

    with open("reconciliation_report.json", encoding="utf-8") as f:
        report = json.load(f)

    assert report["reconciled"] is False
    assert len(report["missing_in_post"]) == 1
    print("✓ Missing key test passed")


def main() -> None:
    print("Running pbi-keep-245 battery...")
    test_perfect_match()
    test_collateral_damage()
    test_missing_key()
    print("\nAll battery tests passed. Tool behaviour is correct.")

CASES = [("perfect-match", test_perfect_match), ("collateral-damage", test_collateral_damage), ("missing-key", test_missing_key)]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if _failed else 0)
