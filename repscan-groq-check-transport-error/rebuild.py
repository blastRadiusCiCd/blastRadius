#!/usr/bin/env python3
"""Born-Terminable rebuild for repscan-groq-check-transport-error — thin wrapper over the
one engine (toolshop/born-terminable/bt.py). Restores exactly what
presence.json declares, from the payload tree; see
born-terminable-STANDARD.md."""
import os
import subprocess
import sys

if os.environ.get("BT_ROOT"):
    BT = os.path.join(os.environ["BT_ROOT"],
                      "workspace/toolshop/born-terminable/bt.py")
else:
    BT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "born-terminable",
                      "bt.py")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, BT, "rebuild", here]))
