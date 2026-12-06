#!/usr/bin/env python3
"""Deterministic intake heartbeat freshness checker.

Replaces all manual activity passes for intake-heartbeat-freshness.
Uses only stdlib. Returns structured JSON and exit code 0 only when fresh.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def check_freshness(heartbeat_path: Path, threshold_seconds: int = 600) -> dict:
    """Return freshness status for a heartbeat sentinel file."""
    if not heartbeat_path.exists():
        return {
            "fresh": False,
            "last_heartbeat": None,
            "age_seconds": None,
            "status": "no_heartbeat_file"
        }

    mtime = heartbeat_path.stat().st_mtime
    last_heartbeat = datetime.fromtimestamp(mtime, tz=timezone.utc)
    now = datetime.now(timezone.utc)
    age = (now - last_heartbeat).total_seconds()

    fresh = age <= threshold_seconds

    return {
        "fresh": fresh,
        "last_heartbeat": last_heartbeat.isoformat(),
        "age_seconds": round(age, 1),
        "status": "fresh" if fresh else "stale"
    }


if __name__ == "__main__":
    path_str = os.environ.get("HEARTBEAT_PATH", "intake_heartbeat.sentinel")
    heartbeat_path = Path(path_str).resolve()

    result = check_freshness(heartbeat_path)

    print(json.dumps(result, indent=2))
    sys.exit(0 if result["fresh"] else 1)
