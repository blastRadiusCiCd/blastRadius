#!/usr/bin/env python3
"""Born-Terminable rebuild for bt-ymfm-staging-fix — thin wrapper over the included patched engine."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent.resolve()
    bt_path = here / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "rebuild", str(here)]))
