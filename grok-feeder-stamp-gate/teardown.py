#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
ancestor = here
while ancestor.name != "toolshop" and ancestor.parent != ancestor:
    ancestor = ancestor.parent
if ancestor.name != "toolshop":
    print("Could not locate born-terminable engine.", file=sys.stderr)
    sys.exit(1)
engine = ancestor / "born-terminable" / "bt.py"
if not engine.exists():
    print("Engine not found at expected path.", file=sys.stderr)
    sys.exit(1)
subprocess.run([sys.executable, str(engine), "teardown", str(here)], check=True)
