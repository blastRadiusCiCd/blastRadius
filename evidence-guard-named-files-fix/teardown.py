#!/usr/bin/env python3
"""Born-Terminable teardown for evidence-guard-named-files-fix — thin wrapper over the engine (toolshop/born-terminable/bt.py)."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def _find_bt():
    for p in [HERE, *HERE.parents]:
        for cand in (p / "born-terminable" / "bt.py", p / "toolshop" / "born-terminable" / "bt.py"):
            if cand.is_file():
                return cand
    raise RuntimeError("bt.py not found")

bt = _find_bt()

if __name__ == "__main__":
    rc = subprocess.call([sys.executable, str(bt), "teardown", str(HERE)])
    sys.exit(rc)
