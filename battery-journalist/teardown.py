#!/usr/bin/env python3
"""Born-terminable teardown for battery-journalist — thin wrapper over
toolshop/born-terminable/bt.py from the standard engine."""
import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    toolshop = here.parent
    engine = toolshop / "born-terminable" / "bt.py"
    sys.exit(subprocess.call([sys.executable, str(engine), "teardown", str(here)]))
