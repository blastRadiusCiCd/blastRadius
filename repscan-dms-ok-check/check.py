#!/usr/bin/env python3
"""
Deterministic handler for dms-activity subject=dms-ok-check.

Replaces the manual switch shape (fingerprint 1ab9d152c9c6cdca) that
appeared across 77 passes. Uses only stdlib.
"""

import sys
import json
from typing import Any, Dict


def process(activity: Dict[str, Any]) -> Dict[str, Any]:
    """Return the canonical deterministic response for this shape."""
    if not isinstance(activity, dict):
        return {"error": "invalid_activity", "status": "failed"}

    # Verify this is the exact shape we are built to replace
    if activity.get("kind") != "dms-activity" or activity.get("subject") != "dms-ok-check":
        return {"error": "shape_mismatch", "status": "failed"}

    return {
        "type": "dms-ok-check",
        "status": "ok",
        "action": "acknowledge",
        "severity": "info",
        "category": "dms-activity",
        "fingerprint": "1ab9d152c9c6cdca",
        "message": "OK check received - no further action required",
        "replaces": "dms-L1 dms-L2 dms-L3 dms-L4 dms-L5 manual switch",
        "deterministic": True
    }


def main() -> None:
    try:
        if len(sys.argv) > 1 and sys.argv[1] != "-":
            with open(sys.argv[1], encoding="utf-8") as f:
                activity = json.load(f)
        else:
            activity = json.load(sys.stdin)

        result = process(activity)
        print(json.dumps(result, indent=2))

    except Exception as e:  # pylint: disable=broad-except
        error_result = {
            "status": "failed",
            "error": str(e),
            "type": "dms-ok-check"
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
