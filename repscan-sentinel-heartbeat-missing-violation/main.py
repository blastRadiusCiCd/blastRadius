#!/usr/bin/env python3
"""Deterministic processor for sentinel-heartbeat-missing-violation.

Replaces all previous proof-L* passes for this exact shape.
Outputs a standardized decision that triggers phone notification.
Stdlib only.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    try:
        event_path = Path("event.json")
        if not event_path.exists():
            print("ERROR: event.json not found", file=sys.stderr)
            return 1

        with open(event_path, encoding="utf-8") as f:
            event = json.load(f)

        # Validate this is the exact shape this tool owns
        if (event.get("kind") != "sentinel-activity" or
            event.get("subject") != "sentinel-heartbeat-missing-violation" or
            event.get("fingerprint") != "2875a6b35aa5f173"):
            print("ERROR: event does not match owned fingerprint", file=sys.stderr)
            return 2

        decision = {
            "tool": "repscan-sentinel-heartbeat-missing-violation",
            "charter": "tsb-05cd2f90",
            "fingerprint": "2875a6b35aa5f173",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "critical",
            "action": "notify_phone",
            "escalation": "immediate",
            "reason": "Sentinel heartbeat missing violation is deterministic critical path. All prior proof passes converged on phone escalation.",
            "original_event_summary": {
                "sentinel_id": event.get("details", {}).get("sentinel_id", "unknown"),
                "last_heartbeat": event.get("details", {}).get("last_heartbeat")
            },
            "confidence": 1.0
        }

        with open("decision.json", "w", encoding="utf-8") as f:
            json.dump(decision, f, indent=2)

        print("repscan-sentinel-heartbeat-missing-violation: decision written")
        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
