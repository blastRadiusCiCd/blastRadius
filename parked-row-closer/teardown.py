#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path


def find_root():
    # the directory containing REGISTRY.json and toolshop-backlog/.
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / "REGISTRY.json").exists() and (current / "toolshop-backlog").is_dir():
            return current
        current = current.parent
    if "BT_ROOT" in os.environ:
        candidate = Path(os.environ["BT_ROOT"]) / "home" / "workspace" / "toolshop"
        if (candidate / "REGISTRY.json").exists() and (candidate / "toolshop-backlog").is_dir():
            return candidate
    raise RuntimeError("Toolshop root not found")


def main():
    root = find_root()
    bt_py = root / "born-terminable" / "bt.py"
    env = os.environ.copy()
    if "BT_ROOT" in os.environ:
        env["BT_ROOT"] = str(Path(os.environ["BT_ROOT"]) / "home" / "workspace" / "toolshop")
    subprocess.check_call(
        [sys.executable, str(bt_py), "teardown", "parked-row-closer"],
        env=env
    )


if __name__ == "__main__":
    main()
