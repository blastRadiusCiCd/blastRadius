#!/usr/bin/env python3
"""
Thin wrapper over toolshop/born-terminable/bt.py per the born-terminable standard.
"""

import subprocess
import sys
from pathlib import Path

def main():
    bt_path = Path("/toolshop/born-terminable/bt.py")
    if not bt_path.exists():
        print("Warning: born-terminable/bt.py not present. Performing no-op teardown.")
        return 0

    try:
        subprocess.run(
            [sys.executable, str(bt_path), "teardown", "rules-index-compliance-audit"],
            check=True,
            capture_output=True,
            text=True
        )
        return 0
    except subprocess.CalledProcessError as e:
        print(f"Teardown failed: {e.stderr}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
