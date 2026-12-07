#!/usr/bin/env python3
"""Born-terminable engine (bt.py) — handles teardown and rebuild per presence.json.
Uses only paths derived from the passed tool directory argument."""
import sys
import json
from pathlib import Path


def load_presence(tool_dir):
    presence_path = Path(tool_dir) / "presence.json"
    with open(presence_path, encoding="utf-8") as f:
        return json.load(f)


def teardown(tool_dir):
    presence = load_presence(tool_dir)
    tool_root = Path(tool_dir)

    # Remove generated outputs (per tool contract). Source files are left intact.
    for output in ("diff.json", "summary.txt"):
        p = tool_root / output
        if p.exists():
            p.unlink()

    print(f"teardown completed for {presence.get('tool', 'unknown')} at {tool_dir}")


def rebuild(tool_dir):
    presence = load_presence(tool_dir)
    tool_root = Path(tool_dir)

    # For this payload-based tool the source files are already present.
    # In full toolshop the payload would be restored from canonical store.
    # Here we ensure the entry point is functional.
    assert (tool_root / "main.py").exists(), "main.py missing after rebuild"

    print(f"rebuild completed for {presence.get('tool', 'unknown')} at {tool_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: bt.py <teardown|rebuild> <tool_directory>", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]
    tool_dir = sys.argv[2]

    if command == "teardown":
        teardown(tool_dir)
    elif command == "rebuild":
        rebuild(tool_dir)
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        sys.exit(1)

    sys.exit(0)
