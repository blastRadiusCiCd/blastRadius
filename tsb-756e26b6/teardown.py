#!/usr/bin/env python3
"""Born-Terminable teardown for tsb-756e26b6 — thin wrapper over
toolshop/born-terminable/bt.py from the standard."""

import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_path = os.path.join(os.path.expanduser("~"), "workspace",
                           "toolshop", "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
