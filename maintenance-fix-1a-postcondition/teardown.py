#!/usr/bin/env python3
"""Born-Terminable teardown for maintenance-fix-1a-postcondition — thin wrapper over the engine (toolshop/born-terminable/bt.py)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_path = os.path.expanduser("~/workspace/toolshop/born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
