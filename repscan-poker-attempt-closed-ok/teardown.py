#!/usr/bin/env python3
"""Thin wrapper over the born-terminable engine (bt.py)."""

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bt = here.parent / "born-terminable" / "bt.py"
    if not bt.is_file():
        bt = Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py"
    r = subprocess.run([sys.executable, str(bt), "teardown", str(here)])
    sys.exit(r.returncode)
