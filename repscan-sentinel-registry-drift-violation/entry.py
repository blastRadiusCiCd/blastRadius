#!/usr/bin/env python3
"""Entry point for repscan-sentinel-registry-drift-violation.

Reads a Sentinel activity report or log from stdin and emits a deterministic
classification and remediation recommendation. Uses only the Python standard
library.
"""
import sys
import json
from typing import Any, Dict


def classify_registry_drift(content: str) -> Dict[str, Any]:
    lower = content.lower()
    has_registry = any(k in lower for k in ("registry", "registries", "docker", "artifact", "container"))
    has_drift = any(k in lower for k in ("drift", "mismatch", "divergence", "inconsistent"))
    has_violation = any(k in lower for k in ("violation", "failed", "failure", "policy failed"))

    is_drift_violation = has_registry and has_drift and has_violation

    return {
        "tool": "repscan-sentinel-registry-drift-violation",
        "violation_type": "sentinel-registry-drift-violation",
        "fingerprint": "0b43b14ea879506e",
        "is_registry_drift_violation": is_drift_violation,
        "confidence": 0.92 if is_drift_violation else 0.15,
        "severity": "HIGH" if is_drift_violation else "INFO",
        "summary": "Registry configuration has drifted from the declared Sentinel policy state." if is_drift_violation else "No registry drift violation detected.",
        "recommended_action": (
            "1. Compare live registry state against the Terraform/Sentinel declaration.\n"
            "2. Identify root cause (manual edit, failed CI apply, upstream change).\n"
            "3. Reconcile by re-applying the configuration or updating the policy baseline.\n"
            "4. Re-run full Sentinel validation before promoting."
        ) if is_drift_violation else "No action required for registry drift.",
        "generated_at": "2026-12-05"
    }


def main() -> None:
    content = sys.stdin.read()
    result = classify_registry_drift(content)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
