#!/usr/bin/env python3
"""Born-Terminable rebuild for repscan-ymfm-door-timeout-fault — thin wrapper over the
one engine (bt.py). Restores exactly what presence.json declares, from the payload tree."""
import os
import subprocess
import sys


def locate_engine():
    bt_root = os.environ.get("BT_ROOT")
    if bt_root:
        candidate = os.path.join(bt_root, "workspace", "toolshop", "born-terminable", "bt.py")
        if os.path.exists(candidate):
            return candidate
    current = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.basename(current) == "toolshop":
            candidate = os.path.join(current, "born-terminable", "bt.py")
            if os.path.exists(candidate):
                return candidate
        current = os.path.dirname(current)
    print("ERROR: bt.py engine not found", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    bt = locate_engine()
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, bt, "rebuild", here]))
