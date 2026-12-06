#!/usr/bin/env python3
"""Autofeeder duplicate and stuck-job guard. Implements AF-FIX-6 (S12)."""

import sys
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def check_guard(state_dir: Path):
    jobs_path = state_dir / "jobs.json"
    if not jobs_path.exists():
        print("OK: No jobs.json present - nothing to guard.")
        return 0, "no-state"

    try:
        with open(jobs_path, encoding="utf-8") as f:
            jobs = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: Cannot read jobs.json: {e}")
        return 2, "bad-state"

    if not isinstance(jobs, list):
        print("ERROR: jobs.json does not contain a list")
        return 2, "bad-state"

    now = datetime.now(timezone.utc)
    seen_hashes = {}
    alerts = []

    for job in jobs:
        job_id = job.get("id", "unknown")
        content_hash = job.get("content_hash")
        started_str = job.get("started_at")

        if not content_hash or not started_str:
            continue

        # Content-hash duplicate guard
        if content_hash in seen_hashes:
            alerts.append(
                f"Duplicate content-hash {content_hash} "
                f"(jobs {seen_hashes[content_hash]} and {job_id})"
            )
        else:
            seen_hashes[content_hash] = job_id

        # Stuck >4h detector
        try:
            started = datetime.fromisoformat(
                started_str.replace("Z", "+00:00")
            )
            duration = now - started
            if duration > timedelta(hours=4):
                hours = duration.total_seconds() / 3600
                alerts.append(
                    f"Job {job_id} stuck for {hours:.1f}h "
                    f"(content-hash {content_hash})"
                )
        except (ValueError, TypeError):
            alerts.append(
                f"Job {job_id} has unparseable timestamp: {started_str}"
            )

    if alerts:
        print("S12: AUTOFEEDER GUARD VIOLATION")
        for alert in alerts:
            print(f"  * {alert}")
        print("\nRecord AF-FIX-6 triggered. Paging phone destination.")
        return 1, "violation"

    print("OK: Autofeeder guard passed. No duplicate content-hashes or jobs stuck >4h.")
    return 0, "clean"


if __name__ == "__main__":
    if len(sys.argv) > 1:
        state_dir = Path(sys.argv[1])
    else:
        state_dir = Path("/var/lib/toolshop/ladder/autofeeder/state")

    if not state_dir.exists():
        print(f"WARNING: State directory {state_dir} does not exist.")
        sys.exit(0)

    code, _status = check_guard(state_dir)
    sys.exit(code)
