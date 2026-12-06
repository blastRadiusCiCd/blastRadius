#!/usr/bin/env python3
"""Born-Terminable teardown for acl-usage-views-consumers — thin wrapper over
toolshop/born-terminable/bt.py (per standard)."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent
    bt_path = here.parent.parent / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt_path), "teardown", str(here)]))
