#!/usr/bin/env python3
"""Born-Terminable teardown for maintenance-fix-3-grant-target-match — thin wrapper over toolshop/born-terminable/bt.py."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    engine = Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py"
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable,
                              str(engine),
                              "teardown", here]))
