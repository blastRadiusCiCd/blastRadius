#!/usr/bin/env python3
"""Born-terminable rebuild for battery-auditor — thin wrapper over
toolshop/born-terminable/bt.py from the standard engine."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    engine = os.path.join(os.path.expanduser("~"),
                          "workspace", "toolshop", "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, engine, "rebuild", here]))
