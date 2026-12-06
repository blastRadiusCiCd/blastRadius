
#!/usr/bin/env python3
"""Thin wrapper over born-terminable/bt.py (teardown verb). Uses __file__ ascent only."""

import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    here = Path(__file__).resolve()
    bt_path = here.parents[1] / "born-terminable" / "bt.py"
    tool_dir = here.parent
    if not bt_path.is_file():
        print("teardown: bt.py not found", file=sys.stderr)
        sys.exit(1)
    cmd = [sys.executable, str(bt_path), "teardown", str(tool_dir)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    sys.exit(result.returncode)
