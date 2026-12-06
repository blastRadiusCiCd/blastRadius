#!/usr/bin/env python3
"""Deterministic handler for courier dispatch transport errors."""

import sys
import json
from typing import Any, Dict


def resolve_transport_error(record: Dict[str, Any]) -> Dict[str, Any]:
    """Apply deterministic policy for transport errors."""
    return {
        "action": "retry_dispatch",
        "delay_seconds": 30,
        "notification": "Dispatch transport error detected. Initiating retry.",
        "destination": "phone",
        "fingerprint": "f69956958f1f60be",
        "status": "resolved_deterministically",
        "original_subject": record.get("subject", "tom-dispatch-transport-error")
    }


def main() -> int:
    try:
        if len(sys.argv) > 1 and sys.argv[1] != "-":
            record = json.loads(sys.argv[1])
        else:
            record = json.load(sys.stdin)

        resolution = resolve_transport_error(record)
        print(json.dumps(resolution, indent=2))
        return 0

    except Exception as e:
        error = {"status": "tool_failure", "error": str(e)}
        print(json.dumps(error, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
