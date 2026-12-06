#!/usr/bin/env python3
import sys
import json
from typing import Dict, Any


def route_actuation_alarm(event: Dict[str, Any]) -> Dict[str, Any]:
    """Route a sentinel actuation alarm based on level and verified fingerprint."""
    level = event.get("actuation_level", 0)
    alarm_id = event.get("alarm_id", "unknown")
    fingerprint = event.get("fingerprint", "")

    if fingerprint != "a1956eb6c9e42c63":
        return {
            "error": "Unexpected fingerprint",
            "handled": False,
            "received_fingerprint": fingerprint
        }

    if level >= 100:
        return {
            "route": "phone",
            "priority": "immediate",
            "action": "escalate_to_primary",
            "message": f"Critical actuation alarm {alarm_id} (L{level}) - immediate response required",
            "destination": "phone"
        }
    elif level >= 50:
        return {
            "route": "team",
            "priority": "high",
            "action": "notify_on_call",
            "message": f"Actuation alarm {alarm_id} (L{level}) routed to team",
            "destination": "phone"
        }
    else:
        return {
            "route": "log",
            "priority": "standard",
            "action": "record_for_review",
            "message": f"Low priority actuation alarm {alarm_id} (L{level}) logged",
            "destination": "log"
        }


def main() -> None:
    if len(sys.argv) > 1:
        try:
            event = json.loads(sys.argv[1])
        except json.JSONDecodeError:
            print(json.dumps({"error": "Invalid JSON input"}))
            sys.exit(1)
    else:
        try:
            event = json.load(sys.stdin)
        except json.JSONDecodeError:
            print(json.dumps({"error": "Invalid JSON input"}))
            sys.exit(1)

    result = route_actuation_alarm(event)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
