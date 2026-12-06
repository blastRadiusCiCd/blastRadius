#!/usr/bin/env python3
"""
repscan-pen-seen-watermark-record

Deterministic tool that records a pen having seen a specific watermark.
Replaces repeated manual phoenix-activity operations. Produces a stable
JSON record and a filesystem artifact for born-terminable presence.
"""

import sys
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path


def record_pen_seen_watermark(pen_id: str, watermark_id: str, timestamp: str = None) -> dict:
    """Core deterministic logic. Must always produce the same output for the same inputs."""
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()

    record = {
        "kind": "pen-seen-watermark-record",
        "pen_id": pen_id,
        "watermark_id": watermark_id,
        "timestamp": timestamp,
        "recorded_by": "repscan-pen-seen-watermark-record",
        "version": "1.0.0"
    }

    # Create stable artifact for presence/teardown/rebuild
    records_dir = Path("records")
    records_dir.mkdir(exist_ok=True)

    artifact_path = records_dir / f"{pen_id}-{watermark_id}.json"
    with open(artifact_path, "w") as f:
        json.dump(record, f, indent=2)

    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Record that a pen has seen a watermark."
    )
    parser.add_argument("--pen-id", required=True, help="Pen identifier")
    parser.add_argument("--watermark-id", required=True, help="Watermark identifier")
    parser.add_argument("--timestamp", help="ISO 8601 timestamp (optional)")

    args = parser.parse_args()

    try:
        record = record_pen_seen_watermark(
            args.pen_id,
            args.watermark_id,
            args.timestamp
        )
        print(json.dumps(record, indent=2))
        return 0
    except Exception as e:
        error = {"error": str(e), "tool": "repscan-pen-seen-watermark-record"}
        print(json.dumps(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
