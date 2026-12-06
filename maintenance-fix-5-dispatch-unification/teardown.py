#!/usr/bin/env python3
"""Born-Terminable teardown for maintenance-fix-5-dispatch-unification — thin wrapper over toolshop/born-terminable/bt.py (resolved via __file__ ascent)."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent
    bt = here.parent / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(bt), "teardown", str(here)]))
