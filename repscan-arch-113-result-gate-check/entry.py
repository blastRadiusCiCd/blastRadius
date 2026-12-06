#!/usr/bin/env python3
"""repscan-arch-113-result-gate-check entry point.

Deterministic gate for repetition scanner results on architecture 113.
Reads a JSON metrics document from stdin (or first CLI argument) and
emits a machine-readable gate verdict. Stdlib only.

Gate rule (production):
    quality_score >= 0.87 AND error_rate <= 0.04 AND coverage >= 0.82
"""
import json
import sys


def check_gate(metrics):
    if not isinstance(metrics, dict):
        print("GATE: FAIL")
        print("reason: input must be a JSON object")
        return 1

    qs = metrics.get("quality_score", 0.0)
    er = metrics.get("error_rate", 1.0)
    cov = metrics.get("coverage", 0.0)

    if qs >= 0.87 and er <= 0.04 and cov >= 0.82:
        print("GATE: PASS")
        print(f"reason: arch-113 metrics within gate (qs={qs:.3f}, er={er:.3f}, cov={cov:.3f})")
        return 0

    print("GATE: FAIL")
    print(f"reason: arch-113 metrics outside gate (qs={qs:.3f}, er={er:.3f}, cov={cov:.3f})")
    return 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        with open(sys.argv[1], encoding="utf-8") as f:
            metrics = json.load(f)
    else:
        metrics = json.load(sys.stdin)

    sys.exit(check_gate(metrics))
