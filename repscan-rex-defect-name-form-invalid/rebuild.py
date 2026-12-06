#!/usr/bin/env python3
"""Born-terminable rebuild wrapper for repscan-rex-defect-name-form-invalid.

Delegates to the single engine (toolshop/born-terminable/bt.py)."""
import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt = os.path.join(os.path.expanduser("~"),
                      "workspace/toolshop/born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "rebuild", here]))
