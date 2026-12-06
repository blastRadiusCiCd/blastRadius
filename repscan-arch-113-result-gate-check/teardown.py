#!/usr/bin/env python3
"""Born-terminable teardown for repscan-arch-113-result-gate-check.
Thin wrapper over the single engine (toolshop/born-terminable/bt.py)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable,
                              os.path.join(here, "../born-terminable/bt.py"),
                              "teardown", here]))
