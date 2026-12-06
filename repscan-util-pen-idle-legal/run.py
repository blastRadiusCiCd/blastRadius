#!/usr/bin/env python3
"""
Deterministic resolver for util-pen-idle-legal utilization activities.
Stdlib only. Implements the fixed policy: pending idle time that has reached
legal clearance is automatically approved.
"""
import sys
import json
import argparse
from pathlib import Path


def resolve_activity(activity: dict) -> dict:
    """Apply deterministic resolution for util-pen-idle-legal pattern."""
    if activity.get("subject") != "util-pen-idle-legal":
        return None

    return {
        "activity_id": activity.get("id") or activity.get("activity_id"),
        "tool": "repscan-util-pen-idle-legal",
        "resolution": "approved",
        "category": "idle_legal",
        "status": "resolved",
        "reason": "Deterministic legal approval for pending idle utilization (charter tsb-054b97a0)",
        "fingerprint": "dfae7f085350de7a"
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Resolve util-pen-idle-legal utilization activities"
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Input JSONL containing flagged utilization activities"
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output JSONL containing resolution records"
    )
    args = parser.parse_args()

    resolutions = []
    processed = 0

    try:
        with open(args.input, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    activity = json.loads(line)
                    resolution = resolve_activity(activity)
                    if resolution:
                        resolutions.append(resolution)
                        processed += 1
                except json.JSONDecodeError as e:
                    print(f"Warning: malformed JSON on line {line_num}: {e}", file=sys.stderr)
    except FileNotFoundError:
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        with open(args.output, "w", encoding="utf-8") as f:
            for resolution in resolutions:
                f.write(json.dumps(resolution, separators=(",", ":")) + "\n")
    except Exception as e:  # pylint: disable=broad-except
        print(f"Error writing output: {e}", file=sys.stderr)
        return 1

    print(f"repscan-util-pen-idle-legal: resolved {processed} activity(s) → {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
