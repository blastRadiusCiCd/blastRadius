#!/usr/bin/env python3
"""Born-Terminable teardown for pipeline-trigger-canary — thin wrapper
over toolshop/born-terminable/bt.py (per bt-standard)."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bt = Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt), "teardown", str(here)]))
