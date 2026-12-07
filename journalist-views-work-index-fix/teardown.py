#!/usr/bin/env python3
"""Born-Terminable teardown for journalist-views-work-index-fix — thin wrapper over bt.py."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent
    bt_path = here / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown"]))
