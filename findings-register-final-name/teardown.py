#!/usr/bin/env python3
"""Born-terminable teardown wrapper for findings-register-final-name.

Thin wrapper over toolshop/born-terminable/bt.py per the born-terminable
standard (bt-standard sha256:c8a6cc92567f)."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    tool_dir = Path(__file__).resolve().parent
    bt_path = Path("~/workspace/toolshop/born-terminable/bt.py").expanduser()
    cmd = [sys.executable, str(bt_path), "teardown", str(tool_dir)]
    sys.exit(subprocess.call(cmd))
