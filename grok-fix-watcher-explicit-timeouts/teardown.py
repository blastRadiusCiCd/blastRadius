#!/usr/bin/env python3
"""Born-Terminable teardown for explicit watcher timeout fixer — thin wrapper over
the engine (bt.py)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_py = os.path.join(os.path.dirname(here), "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, bt_py, "teardown", here]))
