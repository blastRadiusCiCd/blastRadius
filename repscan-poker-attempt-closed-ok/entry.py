#!/usr/bin/env python3
"""Deterministic handler for poker-attempt-closed-ok.

Replaces all previous poker-L* passes for this exact fingerprint.
"""

import sys
import json
from typing import Any, Dict


def process(event: Dict[str, Any]) -> Dict[str, Any]:
    """Apply deterministic logic for the closed-ok poker shape."""
    if event.get("subject") != "poker-attempt-closed-ok":
        return {
            "status": "error",
            "message": "Received unexpected subject"
        }

    return {
        "status": "ok",
        "action": "closed",
        "subject": "poker-attempt-closed-ok",
        "fingerprint": "55fd4591d15a048e",
        "decision": "TERMINATE_SUCCESS",
        "message": "Poker attempt closed successfully via deterministic tool.",
        "destination": "phone",
        "replaces": "poker-L2/poker-L5/poker-L12/poker-L14/poker-L18"
    }


def main() -> int:
    try:
        if len(sys.argv) > 1 and sys.argv[1] != "-":
            with open(sys.argv[1], encoding="utf-8") as f:
                event = json.load(f)
        else:
            event = json.load(sys.stdin)

        result = process(event)

        print(json.dumps(result, indent=2))
        return 0

    except Exception as e:  # pylint: disable=broad-except
        error_result = {
            "status": "error",
            "message": str(e),
            "fingerprint": "55fd4591d15a048e"
        }
        print(json.dumps(error_result, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
