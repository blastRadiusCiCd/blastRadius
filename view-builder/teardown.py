#!/usr/bin/env python3
"""Born-Terminable teardown for view-builder — thin wrapper over the engine."""
import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bt_path = None
    for parent in [here, *list(here.parents)]:
        candidate = parent / "born-terminable" / "bt.py"
        if candidate.is_file():
            bt_path = str(candidate)
            break
    if bt_path is None:
        sys.exit(1)
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", str(here)]))
