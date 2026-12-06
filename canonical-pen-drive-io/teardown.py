#!/usr/bin/env python3
"""Born-terminable teardown for canonical-pen-drive-io — thin wrapper
over toolshop/born-terminable/bt.py per the born-terminable standard."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = str(Path(__file__).parent.resolve())
    engine = str(Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py")
    sys.exit(subprocess.call([sys.executable, engine, "teardown", here]))
