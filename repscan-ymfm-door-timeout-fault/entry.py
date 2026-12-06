#!/usr/bin/env python3
"""Deterministic scanner for ymfm-door-timeout-fault pattern.

Replaces manual passes ymfm-queue-L1, L3-L6 for the recurring pattern
kind=ymfm-activity subject=ymfm-door-timeout-fault fingerprint=725d33f172fbf765.
Stdlib only.
"""

import sys
import json
from typing import Dict, Any


def scan(log_content: str) -> Dict[str, Any]:
    fingerprint = "725d33f172fbf765"
    subject = "ymfm-door-timeout-fault"

    if fingerprint in log_content or subject in log_content:
        return {
            "kind": "ymfm-activity",
            "subject": subject,
            "fingerprint": fingerprint,
            "status": "detected",
            "diagnosis": "Door open command timed out. This is a known recurring fault pattern in ymfm door/queue logs.",
            "recommended_action": "Execute door recalibration sequence, followed by three monitored open/close cycles.",
            "confidence": 0.98,
            "replaces": ["ymfm-queue-L1", "ymfm-queue-L3", "ymfm-queue-L4", "ymfm-queue-L5", "ymfm-queue-L6"]
        }
    return {
        "status": "no_match",
        "message": "No ymfm-door-timeout-fault pattern detected in provided logs."
    }


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python3 entry.py < excerpt.log")
        print("Scans for ymfm-door-timeout-fault (fingerprint 725d33f172fbf765).")
        sys.exit(0)

    log_content = sys.stdin.read()
    result = scan(log_content)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
