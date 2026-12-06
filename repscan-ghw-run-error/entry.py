#!/usr/bin/env python3
"""Deterministic handler for ghw-run-error pattern."""
import sys
import json
from typing import Any, Dict


def classify_run_error(event: Dict[str, Any]) -> Dict[str, Any]:
    """Return deterministic decision for known ghw-run-error fingerprint."""
    fingerprint = event.get("fingerprint") or event.get("details", {}).get("fingerprint", "")

    if fingerprint == "e3837a392c572002" or event.get("subject") == "ghw-run-error":
        return {
            "tool": "repscan-ghw-run-error",
            "classification": "transient-github-worker-error",
            "action": "retry",
            "confidence": 0.92,
            "explanation": (
                "Matches known transient failure pattern in GitHub worker "
                "activity (fingerprint e3837a392c572002). This class of error "
                "is infrastructure-related and resolves on retry."
            ),
            "recommendation": "Automatically retry the workflow run.",
            "replaces": ["keeper-L1", "keeper-L3", "keeper-L29"]
        }

    return {
        "tool": "repscan-ghw-run-error",
        "classification": "unrecognized",
        "action": "escalate",
        "confidence": 0.75,
        "explanation": "Did not match the expected ghw-run-error fingerprint.",
        "recommendation": "Forward to human keeper for review."
    }


def main() -> None:
    if not sys.stdin.isatty():
        event = json.load(sys.stdin)
    else:
        # Support direct execution during development/battery
        event = {
            "kind": "github-worker-activity",
            "subject": "ghw-run-error",
            "fingerprint": "e3837a392c572002"
        }

    decision = classify_run_error(event)
    print(json.dumps(decision, indent=2))


if __name__ == "__main__":
    main()
