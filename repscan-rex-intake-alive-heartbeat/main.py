#!/usr/bin/env python3
"""repscan-rex-intake-alive-heartbeat main entrypoint.

Processes rex-activity heartbeat events using only the Python standard library.
One JSON activity per line on stdin produces one live-heartbeat artifact on stdout.
"""

import sys
import json
from datetime import datetime, timezone
from typing import Any, Dict

def process_heartbeat(activity: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a rex-intake-alive-heartbeat activity into a live heartbeat artifact."""
    if activity.get("subject") != "rex-intake-alive-heartbeat":
        raise ValueError(f"Unsupported subject: {activity.get('subject')}")

    now = datetime.now(timezone.utc).isoformat()

    return {
        "kind": "live-heartbeat",
        "subject": "intake-alive",
        "timestamp": activity.get("timestamp") or now,
        "processed_at": now,
        "status": "alive",
        "fingerprint": "e280070bb1889122",
        "tool": "repscan-rex-intake-alive-heartbeat",
        "original": {
            "fingerprint": activity.get("fingerprint"),
            "payload": activity.get("payload")
        }
    }


def main() -> int:
    """Read activities from stdin, emit heartbeats to stdout."""
    exit_code = 0
    for line_num, line in enumerate(sys.stdin, 1):
        line = line.strip()
        if not line:
            continue
        try:
            activity = json.loads(line)
            result = process_heartbeat(activity)
            print(json.dumps(result, separators=(",", ":")))
        except Exception as e:  # pylint: disable=broad-except
            print(f"ERROR line {line_num}: {e}", file=sys.stderr)
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
