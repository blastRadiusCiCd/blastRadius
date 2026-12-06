#!/usr/bin/env python3
"""Born-Terminable teardown for maintenance-fix-4-envfill-failclosed — thin wrapper over
toolshop/born-terminable/bt.py from the standard in this packet's evidence."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt = os.path.join(os.path.expanduser("~"), "workspace", "toolshop",
                      "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
