#!/usr/bin/env python3
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path


def classify_idle(duration_minutes: int) -> tuple[str, str]:
    """Return (alert_level, recommendation) based on idle time."""
    if duration_minutes < 10:
        return "low", "Continue monitoring"
    elif duration_minutes < 30:
        return "medium", "Consider reallocation or passenger outreach"
    else:
        return "high", "Immediate intervention recommended - it has been idle too long"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="repscan-bus-seat-idle - deterministic processor for bus idle events"
    )
    parser.add_argument("--input", type=Path, required=True,
                       help="Path to input activity JSON")
    parser.add_argument("--output", type=Path, required=True,
                       help="Path to write report JSON")
    args = parser.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8") as f:
            activity = json.load(f)
    except Exception as e:
        print(f"Failed to read input: {e}", file=sys.stderr)
        sys.exit(1)

    seat_id = activity.get("seat_id", "unknown")
    status = activity.get("status", "idle").lower()
    ts = activity.get("timestamp") or datetime.utcnow().isoformat() + "Z"
    idle_minutes = int(activity.get("idle_duration_minutes", 0))

    if status != "idle":
        report = {
            "seat_id": seat_id,
            "status": status,
            "alert_level": "none",
            "recommendation": "No action - not idle",
            "timestamp": ts,
            "processed_by": "repscan-bus-seat-idle",
            "version": "1.0.0"
        }
    else:
        alert_level, recommendation = classify_idle(idle_minutes)
        report = {
            "seat_id": seat_id,
            "status": "idle",
            "idle_duration_minutes": idle_minutes,
            "alert_level": alert_level,
            "recommendation": recommendation,
            "timestamp": ts,
            "processed_by": "repscan-bus-seat-idle",
            "version": "1.0.0"
        }

    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    except Exception as e:
        print(f"Failed to write output: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"repscan-bus-seat-idle: {seat_id} → {report['alert_level']} alert")


if __name__ == "__main__":
    main()
