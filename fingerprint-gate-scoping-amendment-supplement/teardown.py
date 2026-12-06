#!/usr/bin/env python3
"""Born-Terminable teardown for fingerprint-gate-scoping-amendment-supplement — thin wrapper over the engine."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable,
                              os.path.join(here, "../born-terminable/bt.py"),
                              "teardown", here]))
