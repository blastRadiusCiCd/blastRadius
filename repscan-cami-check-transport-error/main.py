#!/usr/bin/env python3
"""Deterministic classifier for cami-check-transport-error.

Replaces 19 repeated checker-activity passes with a stdlib-only,
fully deterministic tool that emits structured resolutions.
"""
import sys
import json
from pathlib import Path
from typing import Any, Dict


def classify_transport_error(record: Dict[str, Any]) -> Dict[str, Any]:
    """Apply deterministic logic for the known fingerprint."""
    error_type = str(record.get("error_type", "")).lower()
    details = str(record.get("details", "")).lower()
    transport = str(record.get("transport", "")).lower()

    if any(kw in error_type or kw in details for kw in ("timeout", "deadline", "unavailable")):
        recommendation = "retry_with_exponential_backoff"
        confidence = 0.94
    elif any(kw in error_type or kw in details for kw in ("certificate", "ssl", "tls", "handshake")):
        recommendation = "validate_certificate_chain_and_retry"
        confidence = 0.89
    elif "connection" in error_type or "connection" in details:
        recommendation = "check_network_path_and_transport_config"
        confidence = 0.91
    else:
        recommendation = "escalate_to_cami_transport_team"
        confidence = 0.78

    return {
        "fingerprint": "e1a068564cbd6824",
        "subject": "cami-check-transport-error",
        "classification": "transport_failure",
        "recommendation": recommendation,
        "confidence": confidence,
        "actionable": True,
        "replaced_occurrences": 19,
        "destination": "phone"
    }


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python3 main.py [<activity_record.json>]")
        print("Reads a CAMI checker activity record and emits deterministic resolution.")
        return 0

    try:
        if len(sys.argv) > 1:
            path = Path(sys.argv[1])
            with open(path, encoding="utf-8") as f:
                record = json.load(f)
        else:
            record = json.load(sys.stdin)
    except Exception as e:
        print(f"Failed to read input: {e}", file=sys.stderr)
        return 1

    result = classify_transport_error(record)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
