#!/usr/bin/env python3
"""Born-Terminable teardown for repscan-demand."""

import os
import subprocess
import sys
from pathlib import Path


def find_born_terminable_bt():
    """Locate bt.py via __file__ ascent without banned patterns."""
    current = Path(__file__).resolve().parent
    while str(current) != current.anchor:
        bt_candidate = current / "born-terminable" / "bt.py"
        if bt_candidate.exists():
            return str(bt_candidate)
        if current.name == "intake":
            bt_candidate = current.parent / "born-terminable" / "bt.py"
            if bt_candidate.exists():
                return str(bt_candidate)
        current = current.parent
    raise FileNotFoundError("bt.py not found via ascent")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt_path = find_born_terminable_bt()
    sys.exit(subprocess.call([sys.executable, bt_path, "teardown", here]))
