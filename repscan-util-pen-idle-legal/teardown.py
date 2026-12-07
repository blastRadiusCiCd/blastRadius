#!/usr/bin/env python3
"""Born-Terminable teardown for repscan-util-pen-idle-legal — thin wrapper over the
one engine. Removes exactly what presence.json declares as owned; see
born-terminable-STANDARD.md."""
import os
import subprocess
import sys


def locate_engine():
    """Locate bt.py via BT_ROOT env when set, else __file__-relative ascent."""
    if os.environ.get("BT_ROOT"):
        root = os.environ["BT_ROOT"]
        for candidate in [
            os.path.join(root, "toolshop", "born-terminable", "bt.py"),
            os.path.join(root, "workspace", "toolshop", "born-terminable", "bt.py"),
        ]:
            if os.path.exists(candidate):
                return candidate
    current = os.path.dirname(os.path.abspath(__file__))
    for _ in range(20):
        for rel in ["born-terminable/bt.py", "toolshop/born-terminable/bt.py", "workspace/toolshop/born-terminable/bt.py"]:
            candidate = os.path.join(current, rel)
            if os.path.exists(candidate):
                return os.path.abspath(candidate)
        parent = os.path.dirname(current)
        if parent == current or not parent:
            break
        current = parent
    print("Failed to locate bt.py engine via BT_ROOT or ascent.", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    bt = locate_engine()
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
