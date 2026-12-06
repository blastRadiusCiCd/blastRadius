#!/usr/bin/env python3
"""Thin wrapper to the born-terminable engine for this tool."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent.resolve()
    bt_path = Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([
        sys.executable,
        str(bt_path),
        "teardown",
        str(here)
    ]))
