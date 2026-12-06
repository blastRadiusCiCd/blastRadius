#!/usr/bin/env python3
"""Thin teardown wrapper for maintenance-fix-6-escalation-reliability."""

import subprocess
import sys
from pathlib import Path


def locate_bt():
    current = Path(__file__).parent
    for ancestor in [current] + list(current.parents):
        candidate = ancestor / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
    return None


if __name__ == "__main__":
    bt_path = locate_bt()
    if not bt_path or not bt_path.exists():
        sys.exit(1)
    result = subprocess.run(
        [sys.executable, str(bt_path)] + sys.argv[1:],
        check=False
    )
    sys.exit(result.returncode)
