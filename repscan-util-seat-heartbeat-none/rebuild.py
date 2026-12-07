#!/usr/bin/env python3
"""Born-Terminable rebuild for repscan-util-seat-heartbeat-none — thin wrapper over the
one engine (toolshop/born-terminable/bt.py). Restores exactly what
presence.json declares, from the payload tree; see born-terminable-STANDARD.md."""
import os
import subprocess
import sys


if __name__ == "__main__":
    if os.environ.get("BT_ROOT"):
        bt = os.path.join(os.environ["BT_ROOT"], "workspace", "toolshop", "born-terminable", "bt.py")
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        toolshop = os.path.dirname(here)
        bt = os.path.join(toolshop, "born-terminable", "bt.py")
        if not os.path.exists(bt):
            current = here
            for _ in range(5):
                current = os.path.dirname(current)
                candidate = os.path.join(current, "born-terminable", "bt.py")
                if os.path.exists(candidate):
                    bt = candidate
                    break
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, bt, "rebuild", here]))
