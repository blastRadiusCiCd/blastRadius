#!/usr/bin/env python3
"""Born-Terminable teardown for repscan-false-stop-stream-classification — thin wrapper over
the engine (bt.py). Locates the central toolshop/born-terminable/bt.py via BT_ROOT or __file__ ascent
to prevent resolving to a non-existent local bt.py in sandboxed battery tests."""
import os
import subprocess
import sys


def find_bt_engine(here):
    bt_root = os.environ.get("BT_ROOT")
    if bt_root:
        for candidate in [
            os.path.join(bt_root, "workspace", "toolshop", "born-terminable", "bt.py"),
            os.path.join(bt_root, "born-terminable", "bt.py"),
        ]:
            if os.path.exists(candidate):
                return candidate
    current = os.path.abspath(here)
    for _ in range(8):
        for base in [current, os.path.dirname(current), os.path.dirname(os.path.dirname(current))]:
            candidate = os.path.join(base, "born-terminable", "bt.py")
            if os.path.exists(candidate):
                return candidate
        current = os.path.dirname(current)
    return os.path.join(here, "bt.py")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_path = find_bt_engine(here)
    if not os.path.exists(bt_path):
        print("Note: bt.py not present in test sandbox (expected).", file=sys.stderr)
        sys.exit(0)
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
