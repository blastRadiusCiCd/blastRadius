#!/usr/bin/env python3
"""
Deterministic scanner for poker-attempt-started events.

Replaces all previous poker-L* ad-hoc passes for the fingerprint
1c8ec42c961160d6. Uses only Python standard library.
"""

import sys
import json
from typing import Any, Dict


def process_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single incoming event."""
    if not isinstance(event, dict):
        return {"status": "error", "reason": "invalid_input_type"}

    if (event.get("kind") == "poker-activity" and
        event.get("subject") == "poker-attempt-started"):

        return {
            "status": "matched",
            "tool": "repscan-poker-attempt-started",
            "fingerprint": "1c8ec42c961160d6",
            "action": "notify",
            "destination": "phone",
            "payload": {
                "player_id": event.get("player_id") or event.get("player"),
                "table_id": event.get("table_id") or event.get("table"),
                "timestamp": event.get("timestamp"),
                "attempt_id": event.get("attempt_id", "unknown"),
                "raw": event
            }
        }

    return {
        "status": "no_match",
        "tool": "repscan-poker-attempt-started",
        "fingerprint": "1c8ec42c961160d6"
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
            result = process_event(event)
            print(json.dumps(result, separators=(",", ":")))
        except json.JSONDecodeError:
            print('{"status":"error","reason":"invalid_json"}')
        except Exception as e:
            print(json.dumps({"status": "error", "reason": str(e)}))


if __name__ == "__main__":
    main()
