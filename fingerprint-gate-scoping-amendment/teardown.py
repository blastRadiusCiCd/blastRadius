#!/usr/bin/env python3
"""Born-Terminable teardown for fingerprint-gate-scoping-amendment —
thin wrapper over the central engine."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    engine = os.path.join(here, "../../born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable,
                              engine,
                              "teardown", here]))
