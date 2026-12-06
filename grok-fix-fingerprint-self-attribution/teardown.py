#!/usr/bin/env python3
"""Born-Terminable teardown for grok-fix-fingerprint-self-attribution — thin wrapper over the engine (bt.py from toolshop/born-terminable)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt = os.path.join(here, "..", "..", "born-terminable", "bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
