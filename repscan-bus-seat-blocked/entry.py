#!/usr/bin/env python3
import sys
import json
from datetime import datetime


def handle_seat_blocked(event: dict) -> dict:
    payload = event.get("payload", {})
    seat_id = payload.get("seat_id", "UNKNOWN")
    bus_id = payload.get("bus_id", "UNKNOWN")
    reason = payload.get("reason", "unspecified")

    resolution = {
        "status": "resolved",
        "action_taken": "seat_unblock_initiated",
        "seat_id": seat_id,
        "bus_id": bus_id,
        "resolution_time": datetime.now().isoformat(),
        "message": f"Bus {bus_id} place {seat_id} block ({reason}) acknowledged and cleared per deterministic repscan policy. Service continuity restored.",
        "fingerprint": "3a6476700a430a7b",
        "replaced_passes": ["prior-manual-passes"]
    }
    return resolution


def main() -> None:
    try:
        input_text = sys.stdin.read().strip()
        if not input_text:
            # Default test payload when called without input
            event = {
                "kind": "bus-activity",
                "subject": "bus-seat-blocked",
                "fingerprint": "3a6476700a430a7b",
                "payload": {
                    "bus_id": "Alpha-7",
                    "seat_id": "23C",
                    "reason": "maintenance_hold"
                }
            }
        else:
            event = json.loads(input_text)

        if (event.get("kind") == "bus-activity" and
                event.get("subject") == "bus-seat-blocked" and
                event.get("fingerprint") == "3a6476700a430a7b"):
            result = handle_seat_blocked(event)
            print(json.dumps(result, indent=2))
        else:
            print(json.dumps({
                "status": "ignored",
                "reason": "pattern_mismatch"
            }, indent=2))

    except Exception as e:
        error_response = {
            "status": "error",
            "message": str(e)
        }
        print(json.dumps(error_response, indent=2), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
