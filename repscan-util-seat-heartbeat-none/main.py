#!/usr/bin/env python3
"""Deterministic handler for util-seat-heartbeat-none.

Replaces all instances of the repeated pattern:
kind=utilization-activity subject=util-seat-heartbeat-none
fingerprint=7e8062a1e49ae96e

This tool provides the single, correct, production behavior that the
138 prior manual passes were attempting to express.
"""
import sys
import json
from typing import Any


def process(line: str) -> str | None:
    line = line.strip()
    if not line:
        return line

    try:
        record: dict[str, Any] = json.loads(line)

        if (record.get("kind") == "utilization-activity" and
                record.get("subject") == "util-seat-heartbeat-none"):

            record["fingerprint"] = "7e8062a1e49ae96e"
            record["status"] = "classified"
            record["category"] = "no_heartbeat"
            record["processed_by"] = "repscan-util-seat-heartbeat-none"
            record["tool"] = "repscan-util-seat-heartbeat-none"

            return json.dumps(record, separators=(",", ":"))

        return line
    except Exception:
        # Non-JSON or malformed lines pass through unchanged (defensive)
        return line


def main() -> None:
    for line in sys.stdin:
        result = process(line)
        if result is not None:
            print(result)


if __name__ == "__main__":
    main()
