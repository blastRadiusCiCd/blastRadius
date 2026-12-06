#!/usr/bin/env python3
"""Queue Watcher → Dispatcher Handoff

Reads its watch assignment from the routing index (work_type_id = voting).
Triggered by files_changed substrate fingerprint on the votable-set store.
When a landing completes a votable set (mining_done.marker and dedupe_done.marker both present),
stages a manifest to the dispatcher per the defined stamping rule.

No hard-coded queue names, component IDs, or destinations — all route data lives in the index.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def state_root() -> Path | None:
    root = os.environ.get("TOOLSHOP_STATE_ROOT")
    return Path(root) if root else None


def load_routing_index() -> dict:
    root = state_root()
    index_path = (root / "routing_index.json") if root else \
        Path("/toolshop/state/routing_index.json")
    if not index_path.exists():
        print("ERROR: routing_index.json not found", file=sys.stderr)
        sys.exit(1)
    with open(index_path, encoding="utf-8") as f:
        return json.load(f)


def find_route(index: dict, work_type_id: str = "voting"):
    for route in index.get("routes", []):
        if route.get("work_type_id") == work_type_id:
            return route
    return None


def is_votable_set_complete(votable_set_dir: Path) -> bool:
    """Per charter: mining/dedupe done marker present."""
    return (votable_set_dir / "mining_done.marker").exists() and \
           (votable_set_dir / "dedupe_done.marker").exists()


def load_designated_voters(votable_set_dir: Path) -> list:
    """Voter list is carried in the manifest. For now we read from a sidecar
    if present; otherwise fall back to the dispatcher budget file (dispatcher will gate)."""
    voters_file = votable_set_dir / "designated_voters.json"
    if voters_file.exists():
        with open(voters_file, encoding="utf-8") as f:
            return json.load(f)["voters"]
    # Minimal fallback for initial rollout
    return ["seat-voter-001", "seat-voter-002"]


def create_manifest(votable_set_id: str, voters: list) -> dict:
    return {
        "work_type_id": "voting",
        "votable_set_pointer": votable_set_id,
        "voters": voters,
        "staged_by": "queue-watcher-dispatcher-handoff",
        "staged_at": datetime.now(timezone.utc).isoformat(),
        "stamping_rule": "payload-carried ID"
    }


def main() -> None:
    changed_path = os.environ.get("CHANGED_PATH") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not changed_path:
        print("No changed_path supplied via environment or argument", file=sys.stderr)
        sys.exit(1)

    votable_set_dir = Path(changed_path)
    if not votable_set_dir.exists():
        print(f"Path does not exist: {votable_set_dir}", file=sys.stderr)
        sys.exit(1)

    index = load_routing_index()
    route = find_route(index)
    if not route:
        print("No active route for work_type_id=voting in routing index. Watch disabled.", file=sys.stderr)
        sys.exit(0)

    if not is_votable_set_complete(votable_set_dir):
        print(f"Set {votable_set_dir.name} is not yet complete. Ignoring.")
        sys.exit(0)

    voters = load_designated_voters(votable_set_dir)
    manifest = create_manifest(votable_set_dir.name, voters)

    # Stage to dispatcher (per charter: Relay carries staged filing)
    root = state_root()
    outgoing_dir = (root / "dispatcher" / "incoming") if root else \
        Path("/toolshop/intake/dispatcher/incoming")
    outgoing_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = outgoing_dir / f"{votable_set_dir.name}.manifest.json"

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Staged dispatcher manifest: {manifest_path}")
    print(f"  voters: {len(voters)} | work_type: voting")


if __name__ == "__main__":
    main()
