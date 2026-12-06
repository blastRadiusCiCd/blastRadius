#!/usr/bin/env python3
"""Applies target-based grant selection when repairing a launch environment.
Iterates every launch-env-repair grant row and selects the one whose target
matches the manifest before any predicate is evaluated."""
import json
import os
import sys
from pathlib import Path

def repair_launch_env(manifest):
    grant_rows = [
        {
            "id": "GRT-014",
            "target": "forge-max:forge-max:repair-launch-env",
            "predicates": ["allow"],
            "action": "repair"
        },
        {
            "id": "GRT-016",
            "target": "forge-keeper:keeper:repair-launch-env",
            "predicates": ["allow"],
            "action": "keep"
        },
    ]

    job = manifest.get("job", "")
    tool = manifest.get("tool", "")
    code = manifest.get("code", "")
    manifest_target = f"{job}:{tool}:{code}"

    selected = None
    for row in grant_rows:
        if row.get("target") == manifest_target:
            selected = row
            break
    if not selected:
        selected = grant_rows[0]

    log_path = Path(os.environ.get("WORKSPACE", "/tmp")) / "repair.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"REPAIR_LOG: selected grant {selected['id']} "
                f"for target {manifest_target}\n")
        f.write(f"Action: {selected.get('action', 'repair')}\n")

    print(f"Selected grant: {selected['id']}")
    return selected


if __name__ == "__main__":
    raw = os.environ.get("MANIFEST", '{"job":"forge-keeper","tool":"keeper",'
                                    '"code":"repair-launch-env"}')
    try:
        manifest = json.loads(raw)
    except Exception:
        manifest = {"job": "forge-keeper", "tool": "keeper",
                    "code": "repair-launch-env"}
    repair_launch_env(manifest)
    sys.exit(0)
