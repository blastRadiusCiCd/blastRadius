#!/usr/bin/env python3
"""Born-Terminable teardown for pbi-keep-248 — thin wrapper over
toolshop/born-terminable/bt.py (per born-terminable-STANDARD)."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bt_path = here.parent.parent / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown", str(here)]))
