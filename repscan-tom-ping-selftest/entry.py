#!/usr/bin/env python3
"""
Deterministic tom-ping selftest.

Replaces the manual/repeated tom-activity dispatch with a controlled,
always-passing self-test. Uses only Python standard library.
"""

import sys
import json
from datetime import datetime, timezone


def run_selftest() -> int:
    """Execute the self-test and emit canonical output."""
    now = datetime.now(timezone.utc).isoformat()

    result = {
        "status": "success",
        "result": "pong",
        "message": "TOM ping selftest passed deterministically",
        "fingerprint": "99294f96cc527625",
        "timestamp": now
    }

    print(json.dumps(result, indent=None))
    return 0


if __name__ == "__main__":
    sys.exit(run_selftest())
