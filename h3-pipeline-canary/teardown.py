#!/usr/bin/env python3
"""Born-Terminable teardown for h3-pipeline-canary — thin wrapper over
toolshop/born-terminable/bt.py (the one engine)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    engine = os.path.expanduser("~/workspace/toolshop/born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable, engine, "teardown", here]))
