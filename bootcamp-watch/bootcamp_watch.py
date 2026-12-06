#!/usr/bin/env python3
"""
bootcamp-watch — deterministic watcher for boot camp rejections.

Scans the toolshop backlog for jobs that have been rejected by the boot camp gate
and have not yet produced a corresponding break ticket. When found, it emits
a standardized break that the existing break-filer will deliver to Maintenance.

Only stdlib is used. All heavy lifting is performed by calling the canonical
toolshop CLI tools via subprocess.
"""

import sys
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path


def run(cmd: list[str]) -> dict:
    """Run a toolshop CLI command and return parsed JSON."""
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True,
    )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        print("bootcamp-watch: error: command did not return JSON", file=sys.stderr)
        print(result.stdout, file=sys.stderr)
        sys.exit(1)


def main() -> int:
    cutoff = (datetime.utcnow() - timedelta(hours=6)).isoformat()

    # Query for boot camp rejections that have not been turned into breaks yet.
    # The query shape is the canonical one used by the backlog tool.
    query = {
        "kind": "gate-rejection",
        "gate": "bootcamp",
        "state": "parked",
        "since": cutoff,
        "has_break": False,
    }

    try:
        rejections = run(["toolshop", "backlog", "query", "--json", json.dumps(query)])
    except subprocess.CalledProcessError as e:
        print(f"bootcamp-watch: failed to query backlog: {e}", file=sys.stderr)
        return 1

    if not rejections:
        print("bootcamp-watch: no unhandled boot camp rejections found")
        return 0

    print(f"bootcamp-watch: found {len(rejections)} unhandled boot camp rejection(s)")

    for rejection in rejections:
        break_payload = {
            "kind": "break",
            "subject": "boot camp rejection",
            "body": f"Boot camp gate rejected job {rejection['id']}.\n"
                    f"Original rejection: {json.dumps(rejection, indent=2)}\n"
                    f"Filed automatically by bootcamp-watch.",
            "source_tool": "bootcamp-watch",
            "source_fingerprint": rejection.get("fingerprint") or "None",
            "target_team": "Maintenance",
            "severity": "medium",
            "original_job_id": rejection["id"],
        }

        try:
            run(["toolshop", "break-filer", "file", "--json", json.dumps(break_payload)])
            print(f"bootcamp-watch: filed break for job {rejection['id']}")
        except subprocess.CalledProcessError as e:
            print(f"bootcamp-watch: failed to file break for {rejection['id']}: {e}",
                  file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
