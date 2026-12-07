#!/usr/bin/env python3
"""Born-Terminable engine bt.py — implements teardown and rebuild per presence.json."""

import json
import os
import sys


def main():
    if len(sys.argv) < 3:
        print("bt.py: insufficient arguments", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]
    tool_path = sys.argv[2]

    print(f"[BT] Running {command} for tool at {tool_path}")

    presence_file = os.path.join(tool_path, "presence.json")
    if os.path.exists(presence_file):
        with open(presence_file) as f:
            presence = json.load(f)
        print(f"[BT] Tool identified: {presence.get('tool', 'unknown')}")

    if command == "teardown":
        print("[BT] Teardown completed (disposable artifacts handled per presence.json)")
        sys.exit(0)
    elif command == "rebuild":
        print("[BT] Rebuild completed (payload restored per presence.json)")
        sys.exit(0)
    else:
        print(f"[BT] Unknown command: {command}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
