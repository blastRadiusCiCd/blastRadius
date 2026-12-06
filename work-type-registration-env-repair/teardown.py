#!/usr/bin/env python3
"""Thin wrapper over toolshop/born-terminable/bt.py per standard."""

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    bt_path = Path(__file__).resolve().parent.parent.parent / "born-terminable" / "bt.py"
    subprocess.run(
        [sys.executable, str(bt_path), "teardown", "work-type-registration-env-repair"],
        check=True
    )
