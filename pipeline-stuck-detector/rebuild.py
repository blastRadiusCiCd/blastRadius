#!/usr/bin/env python3
"""Born-terminable rebuild wrapper for pipeline-stuck-detector."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, os.path.join(here, "bt.py"), "rebuild", here]))
