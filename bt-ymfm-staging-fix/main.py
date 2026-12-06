#!/usr/bin/env python3
"""Thin CLI delegating to the included patched bt.py engine."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent.resolve()
    bt_py = here / "bt.py"
    if not bt_py.is_file():
        print("ERROR: bt.py not found beside main.py", file=sys.stderr)
        sys.exit(1)
    cmd = [sys.executable, str(bt_py)] + sys.argv[1:]
    sys.exit(subprocess.call(cmd))
