#!/usr/bin/env python3
"""Born-Terminable teardown for tsb-manual-20261205210300 — thin wrapper over
the engine (toolshop/born-terminable/bt.py)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_path = os.path.abspath(os.path.join(here, "..", "..", "born-terminable", "bt.py"))
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
