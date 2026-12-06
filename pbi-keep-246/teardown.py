#!/usr/bin/env python3
"""Born-terminable teardown for pbi-keep-246 — thin wrapper over the central engine."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bt_path = here.parent.parent / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown", str(here)]))
