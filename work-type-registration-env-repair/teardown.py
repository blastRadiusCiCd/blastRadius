#!/usr/bin/env python3
"""Born-Terminable teardown for work-type-registration-env-repair — thin wrapper over
the engine (bt.py in this directory)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable,
                              os.path.join(here, "bt.py"),
                              "teardown", here]))
