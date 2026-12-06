#!/usr/bin/env python3
"""repscan-courier-inbox-diff entry point.

Computes a deterministic diff between two courier inbox snapshots
using only Python standard library. Produces diff.json and summary.txt.
"""

import sys
import json
from datetime import datetime
from pathlib import Path


def load_inbox(path: Path):
    """Load inbox JSON."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def compute_diff(previous: dict, current: dict) -> dict:
    """Compute added, changed, and removed messages."""
    prev_messages = previous.get("messages", [])
    curr_messages = current.get("messages", [])

    prev_by_id = {msg.get("id"): msg for msg in prev_messages if "id" in msg}
    curr_by_id = {msg.get("id"): msg for msg in curr_messages if "id" in msg}

    added = [curr_by_id[cid] for cid in curr_by_id.keys() - prev_by_id.keys()]
    removed = list(prev_by_id.keys() - curr_by_id.keys())
    changed = []

    for cid, cmsg in curr_by_id.items():
        if cid in prev_by_id and prev_by_id[cid] != cmsg:
            changed.append({
                "id": cid,
                "previous": prev_by_id[cid],
                "current": cmsg
            })

    return {
        "added": added,
        "changed": changed,
        "removed": removed,
        "stats": {
            "added": len(added),
            "changed": len(changed),
            "removed": len(removed),
            "timestamp": datetime.now().isoformat()
        }
    }


def main():
    if len(sys.argv) != 3:
        print("Usage: entry.py <previous.json> <current.json>", file=sys.stderr)
        sys.exit(1)

    prev_path = Path(sys.argv[1])
    curr_path = Path(sys.argv[2])

    if not prev_path.exists() or not curr_path.exists():
        print("Error: one or both input files not found", file=sys.stderr)
        sys.exit(1)

    previous = load_inbox(prev_path)
    current = load_inbox(curr_path)

    diff = compute_diff(previous, current)

    with open("diff.json", "w", encoding="utf-8") as f:
        json.dump(diff, f, indent=2, ensure_ascii=False)

    summary = [
        "Courier Inbox Diff Report",
        "=========================",
        f"Added   : {diff['stats']['added']}",
        f"Changed : {diff['stats']['changed']}",
        f"Removed : {diff['stats']['removed']}",
        f"Run at  : {diff['stats']['timestamp']}",
        "",
        "Output consumed by repetition scanner pipeline."
    ]

    with open("summary.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(summary))

    print("repscan-courier-inbox-diff: completed")
    print(f"Summary: +{diff['stats']['added']} Δ{diff['stats']['changed']} -{diff['stats']['removed']}")


if __name__ == "__main__":
    main()
