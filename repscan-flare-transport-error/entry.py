#!/usr/bin/env python3
"""Deterministic processor for flare-transport-error events.

Replaces all repetitive manual handling of the known fingerprint
a744db99889ee510. Uses only stdlib.
"""
import sys
import json
from datetime import datetime
from typing import Any


def process_transport_errors(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Core deterministic logic for flare-transport-error events."""
    if not events:
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "fingerprint": "a744db99889ee510",
            "subject": "flare-transport-error",
            "total_occurrences": 0,
            "unique_contexts": 0,
            "recommendation": "No events to process.",
            "status": "clean"
        }

    # Group by any additional context present (message, endpoint, code, etc.)
    contexts = {}
    for event in events:
        ctx = event.get("context") or event.get("message") or event.get("endpoint") or "unspecified"
        contexts[ctx] = contexts.get(ctx, 0) + 1

    report = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "fingerprint": "a744db99889ee510",
        "subject": "flare-transport-error",
        "total_occurrences": len(events),
        "unique_contexts": len(contexts),
        "context_breakdown": contexts,
        "recommendation": "Transport layer instability detected. Review connection pooling, retry configuration, and upstream service health.",
        "status": "actionable"
    }

    return report


def main() -> int:
    # Battery self-test hook
    if len(sys.argv) > 1 and sys.argv[1] == "--battery":
        test_events = [
            {"kind": "flare-activity", "subject": "flare-transport-error", "fingerprint": "a744db99889ee510", "message": "connection reset"},
            {"kind": "flare-activity", "subject": "flare-transport-error", "fingerprint": "a744db99889ee510", "message": "timeout"}
        ]
        report = process_transport_errors(test_events)
        print(json.dumps(report, indent=2))
        print("\n--- PHONE MESSAGE ---")
        print(f"FLARE TRANSPORT ERROR: {report['total_occurrences']} occurrences (fingerprint a744db99889ee510)")
        return 0

    # Production path: read JSON array from stdin
    input_text = sys.stdin.read().strip()
    if not input_text:
        events = []
    else:
        try:
            data = json.loads(input_text)
            events = data if isinstance(data, list) else [data]
        except json.JSONDecodeError:
            print("Error: Invalid JSON input", file=sys.stderr)
            return 1

    report = process_transport_errors(events)

    # Output structured report
    print(json.dumps(report, indent=2))

    # Phone destination payload
    phone_message = (
        f"FLARE TRANSPORT ERROR\n"
        f"Count: {report['total_occurrences']}\n"
        f"Fingerprint: a744db99889ee510\n"
        f"Unique contexts: {report['unique_contexts']}\n"
        f"Recommendation: {report['recommendation']}"
    )
    print("\n--- PHONE MESSAGE ---")
    print(phone_message)

    return 0


if __name__ == "__main__":
    sys.exit(main())
