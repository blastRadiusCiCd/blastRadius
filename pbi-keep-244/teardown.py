#!/usr/bin/env python3
"""Born-terminable teardown for pbi-keep-244 — thin wrapper over the engine."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    tool_dir = Path(__file__).parent.resolve()
    bt_path = tool_dir.parent.parent / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown", str(tool_dir)]))
