#!/usr/bin/env python3
"""
repscan-cami-check-dispatch-ok/entry.py

Deterministic intake handler for CAMI checker dispatch-ok events.
Uses only Python standard library as required.
"""
import sys
import json
from datetime import datetime, timezone
from typing import Any, Dict


def normalize_event(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and normalize fields from a cami-check-dispatch-ok event."""
    if raw.get("subject") != "cami-check-dispatch-ok":
        raise ValueError("Event subject must be cami-check-dispatch-ok")

    payload = raw.get("payload", {})

    normalized = {
        "tool": "repscan-cami-check-dispatch-ok",
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "original_timestamp": raw.get("timestamp"),
        "dispatch_id": payload.get("dispatch_id"),
        "order_id": payload.get("order_id"),
        "customer_id": payload.get("customer_id"),
        "status": payload.get("status", "ok"),
        "verified": True,
        "checker": "cami",
        "details": payload.get("details", "Dispatch criteria satisfied"),
        "fingerprint": "93d454b6fafd1e93",
        "charter_id": "tsb-6d421013"
    }

    # Simple validation
    if not normalized["dispatch_id"]:
        normalized["verified"] = False
        normalized["details"] = "Missing dispatch_id"

    return normalized


def main() -> None:
    try:
        # Read from stdin (standard toolshop intake pattern)
        event = json.load(sys.stdin)

        result = normalize_event(event)
        print(json.dumps(result, indent=None))

        # Success exit code
        sys.exit(0)

    except Exception as e:
        error_payload = {
            "tool": "repscan-cami-check-dispatch-ok",
            "status": "error",
            "message": str(e),
            "charter_id": "tsb-6d421013"
        }
        print(json.dumps(error_payload), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
