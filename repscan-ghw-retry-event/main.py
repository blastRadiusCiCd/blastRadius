#!/usr/bin/env python3
"""Deterministic scanner for github-worker retry events.

Replaces repeated keeper passes on the exact shape:
kind=github-worker-activity, subject=ghw-retry-event,
fingerprint=f54f511605214653.
"""
import sys
import json
from typing import Any, Dict


def scan(event: Dict[str, Any]) -> Dict[str, Any]:
    """Apply deterministic recognition for the target retry-event shape."""
    if not isinstance(event, dict):
        return {
            "status": "error",
            "message": "input must be a JSON object"
        }

    kind = event.get("kind")
    subject = event.get("subject")

    if kind == "github-worker-activity" and subject == "ghw-retry-event":
        return {
            "status": "matched",
            "fingerprint": "f54f511605214653",
            "action": "handle_as_retry",
            "recommendation": "Recognized GitHub worker retry event. Apply retry policy and suppress duplicate keeper review.",
            "replaces": "keeper-L2, keeper-L24, keeper-L30",
            "deterministic": True
        }

    return {
        "status": "no_match",
        "message": "Not a ghw-retry-event"
    }


def main() -> None:
    try:
        input_text = sys.stdin.read().strip()
        event = json.loads(input_text) if input_text else {}
        result = scan(event)
        print(json.dumps(result, indent=2))
        sys.exit(0)
    except json.JSONDecodeError:
        print(json.dumps({
            "status": "error",
            "message": "invalid JSON on stdin"
        }, indent=2))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
