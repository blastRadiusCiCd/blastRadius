#!/usr/bin/env python3
"""Born-terminable teardown for tsb-0b714edb — thin wrapper over
toolshop/born-terminable/bt.py."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = str(Path(__file__).parent.resolve())
    bt = str(Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
