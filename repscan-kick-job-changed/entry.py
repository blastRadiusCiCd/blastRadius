#!/usr/bin/env python3
"""Entry point for repscan-kick-job-changed.

Processes a kick-job-changed event (from stdin or first argument)
and emits a standardized notification for downstream consumers
(including the phone destination). Stdlib only.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def main() -> int:
    # Accept event from stdin or as a file argument
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        event_path = Path(sys.argv[1])
        event = json.loads(event_path.read_text())
    else:
        event = json.load(sys.stdin)

    job_id = event.get("job_id") or event.get("id") or "unknown"
    previous = event.get("previous_status") or event.get("old_status") or "unknown"
    current = event.get("current_status") or event.get("status") or "changed"
    ts = event.get("timestamp") or datetime.now().isoformat()

    notification = {
        "tool": "repscan-kick-job-changed",
        "kind": "kickrunner-activity",
        "subject": "kick-job-changed",
        "job_id": job_id,
        "previous_status": previous,
        "current_status": current,
        "timestamp": ts,
        "processed_at": datetime.now().isoformat(),
        "action": "notify",
        "destination": "phone",
        "message": f"Job {job_id} changed from {previous} → {current}"
    }

    print(json.dumps(notification, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
