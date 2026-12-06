#!/usr/bin/env python3
"""Born-terminable teardown wrapper for pbi-keep-242."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    engine = Path.home() / "workspace" / "toolshop" / "born-terminable" / "bt.py"
    here = Path(__file__).parent.resolve()
    sys.exit(subprocess.call([sys.executable, str(engine), "teardown", str(here)]))
