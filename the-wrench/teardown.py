#!/usr/bin/env python3
"""Born-Terminable teardown for the-wrench — thin wrapper over the engine."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    # resolve via __file__ ascent
    bt_path = None
    current = here
    for _ in range(8):
        candidate = os.path.join(current, "born-terminable", "bt.py")
        if os.path.exists(candidate):
            bt_path = candidate
            break
        parent = os.path.dirname(current)
        if parent == current or not parent:
            break
        current = parent
    if not bt_path:
        bt_path = os.path.join(here, "..", "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
