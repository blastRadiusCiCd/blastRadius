#!/usr/bin/env python3
"""repscan-tom-dispatch-ok entry point.

Deterministic scanner for courier dispatch success events. Replaces all
previous passes matching the recurring fingerprint.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def scan_tom_dispatch_ok(event: dict) -> dict:
    """Core deterministic logic for the tom-dispatch-ok shape."""
    if not isinstance(event, dict):
        return {
            "status": "error",
            "reason": "input_not_dict",
            "fingerprint": "743b036cd4532cdb"
        }

    if (event.get("kind") != "tom-activity" or
            event.get("subject") != "tom-dispatch-ok"):
        return {
            "status": "mismatch",
            "reason": "wrong_subject",
            "fingerprint": "743b036cd4532cdb",
            "observed_kind": event.get("kind"),
            "observed_subject": event.get("subject")
        }

    return {
        "status": "ok",
        "scanner": "repscan-tom-dispatch-ok",
        "fingerprint": "743b036cd4532cdb",
        "action": "dispatch_confirmed",
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "replaces": "14 prior passes (L6, L8, L11, L17, L69, ...)",
        "outcome": "validated",
        "message": "Courier dispatch validated. Recurring cost eliminated."
    }


def main() -> None:
    input_path = sys.argv[1] if len(sys.argv) > 1 else "event.json"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "result.json"

    event = json.loads(Path(input_path).read_text())

    result = scan_tom_dispatch_ok(event)

    Path(output_path).write_text(json.dumps(result, indent=2))

    # Also emit to stdout for pipeline visibility
    print(json.dumps(result))


if __name__ == "__main__":
    main()
