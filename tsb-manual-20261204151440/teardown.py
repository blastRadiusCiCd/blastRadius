#!/usr/bin/env python3
"""Born-Terminable teardown for tsb-manual-20261204151440 — thin wrapper over
toolshop/born-terminable/bt.py from the born-terminable standard."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt = os.path.expanduser("~/workspace/toolshop/born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
