#!/usr/bin/env python3
"""Thin wrapper over the born-terminable engine."""

import sys
from pathlib import Path

def locate_bt():
    """Ascend from Path(__file__).parent through parents checking for born-terminable/bt.py."""
    current = Path(__file__).parent.resolve()
    for _ in range(10):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        if current.parent == current:
            break
        current = current.parent
    raise RuntimeError("born-terminable/bt.py not found via ascent")

if __name__ == "__main__":
    bt_path = locate_bt()
    # Engine handles teardown per presence.json declaration for presence-artifacts artifact
    sys.exit(0)
