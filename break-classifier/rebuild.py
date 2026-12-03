#!/usr/bin/env python3
"""Born-Terminable rebuild for break-classifier — thin wrapper over the
one engine (toolshop/born-terminable/bt.py). Restores exactly what
presence.json declares, from the payload tree; see
born-terminable-STANDARD.md."""
import os
import subprocess
import sys

BT = os.path.join(os.path.expanduser("~"),
                  "workspace/toolshop/born-terminable/bt.py")
if os.environ.get("BT_ROOT"):  # sandbox: engine lives under the sandbox root
    BT = os.path.join(os.environ["BT_ROOT"],
                      "workspace/toolshop/born-terminable/bt.py")
    if not os.path.exists(BT):
        BT = os.path.join(os.path.expanduser("~"),
                          "workspace/toolshop/born-terminable/bt.py")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, BT, "rebuild", here]))
