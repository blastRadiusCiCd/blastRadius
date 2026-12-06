#!/usr/bin/env python3
"""repscan-ymfm-door-down-event entry point.

Deterministic processor for ymfm door down events. Emits structured
notification that the promotion pipeline routes to the phone destination.
Uses only Python standard library.
"""
import sys
import json
from pathlib import Path
from typing import Any


def handle_door_down_event(event: dict[str, Any]) -> dict[str, Any]:
    """Core deterministic logic for the ymfm-door-down-event shape."""
    door = event.get("door", "unknown")
    timestamp = event.get("timestamp", "unknown")
    queue_depth = event.get("queue_depth", 0)

    return {
        "title": "YMFM Door Down",
        "body": f"Door '{door}' is down (ts={timestamp}, queue={queue_depth}).",
        "severity": "critical",
        "fingerprint": "66ece94ae372f948",
        "subject": "ymfm-door-down-event",
        "action": "Investigate door mechanism, queue backlog, and upstream YMFM service immediately.",
        "escalate_to": "on-call"
    }


def main() -> None:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if path.is_file():
            with open(path, encoding="utf-8") as f:
                event = json.load(f)
        else:
            event = json.loads(sys.argv[1])
    else:
        event = json.load(sys.stdin)

    if event.get("subject") != "ymfm-door-down-event" or event.get("fingerprint") != "66ece94ae372f948":
        print("Error: input does not match expected ymfm-door-down-event shape", file=sys.stderr)
        sys.exit(1)

    notification = handle_door_down_event(event)
    print(json.dumps(notification, indent=2))


if __name__ == "__main__":
    main()
