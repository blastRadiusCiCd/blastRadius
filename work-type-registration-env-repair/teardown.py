#!/usr/bin/env python3
"""Thin wrapper over bt.py (local copy preferred). Layout-independent per tsb-wtrenvr2."""

import subprocess
import sys
from pathlib import Path


def find_bt(tool_root: Path) -> Path:
    local = tool_root / "bt.py"
    if local.is_file():
        return local
    current = tool_root.resolve()
    for _ in range(12):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        if current == current.parent:
            break
        current = current.parent
    raise RuntimeError("bt.py not found via local copy or __file__ ascent")


if __name__ == "__main__":
    tool_root = Path(__file__).resolve().parent
    bt_path = find_bt(tool_root)
    subprocess.run(
        [sys.executable, str(bt_path), "teardown", "work-type-registration-env-repair"],
        check=True
    )
