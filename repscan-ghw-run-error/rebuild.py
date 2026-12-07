#!/usr/bin/env python3
"""Born-Terminable rebuild for repscan-ghw-run-error — thin wrapper over the
one engine (bt.py). Restores exactly what presence.json declares, from the
payload tree; see born-terminable-STANDARD.md."""
import os
import subprocess
import sys


def locate_bt():
    if os.environ.get("BT_ROOT"):
        root = os.environ["BT_ROOT"]
        return os.path.join(root, "workspace", "toolshop", "born-terminable", "bt.py")
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(10):
        candidate = os.path.join(d, "born-terminable", "bt.py")
        if os.path.exists(candidate):
            return candidate
        d = os.path.dirname(d)
    raise RuntimeError("bt.py not found")


if __name__ == "__main__":
    bt = locate_bt()
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, bt, "rebuild", here]))
