#!/usr/bin/env python3
"""Born-Terminable teardown for bootcamp-outcome-freshness-fix — thin wrapper over
the engine (bt.py in toolshop/born-terminable)."""
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    here = Path(__file__).parent.resolve()
    # resolve via __file__-ascent (no expanduser or workspace literal)
    engine = here.parent / "born-terminable" / "bt.py"
    current = here
    for _ in range(6):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.exists():
            engine = candidate
            break
        if current.parent == current:
            break
        current = current.parent
    sys.exit(subprocess.call([sys.executable, str(engine), "teardown", str(here)]))
