#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    here = Path(__file__).parent
    bt_path = None
    current = here
    for _ in range(6):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.exists():
            bt_path = candidate
            break
        if current.parent == current:
            break
        current = current.parent
    if not bt_path:
        sys.exit(1)
    cmd = [sys.executable, str(bt_path), "teardown", str(here)]
    sys.exit(subprocess.call(cmd))
