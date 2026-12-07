#!/usr/bin/env python3
"""Born-Terminable teardown for work-type-registration-env-repair — thin wrapper over
toolshop/born-terminable/bt.py (found via __file__ ascent only)."""
import os
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    p = Path(__file__).resolve().parent
    bt_path = None
    while p != p.parent:
        candidate = p / "born-terminable" / "bt.py"
        if candidate.is_file():
            bt_path = candidate
            break
        p = p.parent
    if not bt_path:
        print("bt.py not found via __file__ ascent", file=sys.stderr)
        sys.exit(1)
    here = str(Path(__file__).parent)
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown", here]))
