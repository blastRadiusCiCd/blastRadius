#!/usr/bin/env python3
"""Deterministic handler for sentinel-actuation-fired events.

Replaces the repeated manual pass shape (kind=sentinel-activity
subject=sentinel-actuation-fired fingerprint=40f4e69d1c8358c8).
"""
import json
import sys
from datetime import datetime
from pathlib import Path


def main():
    try:
        if len(sys.argv) > 1 and sys.argv[1].strip():
            event = json.loads(sys.argv[1])
        else:
            event = json.loads(sys.stdin.read().strip())
    except Exception as e:
        print(f"ERROR: Failed to parse input: {e}", file=sys.stderr)
        sys.exit(1)

    if event.get("subject") != "sentinel-actuation-fired":
        print("IGNORED: not a sentinel-actuation-fired event", file=sys.stderr)
        return

    ts = datetime.now().isoformat()
    fingerprint = event.get("fingerprint", "unknown")
    details = event.get("details", "")

    log_line = f"{ts} ACTUATION-FIRED fingerprint={fingerprint} details={details}\n"

    log_dir = Path.home() / "workspace" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "repscan-sentinel-actuation-fired.log"
    with log_path.open("a", encoding="utf-8", errors="replace") as fh:
        fh.write(log_line)

    print(f"HANDLED sentinel-actuation-fired at {ts}")
    print("PHONE: Sentinel actuation fired event processed deterministically. No manual review required.")


if __name__ == "__main__":
    main()
