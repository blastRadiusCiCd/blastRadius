#!/usr/bin/env python3
"""Born-Terminable teardown for tsb-manual-20261205220629 — thin wrapper over
toolshop/born-terminable/bt.py from the standard in the charter."""

import os
import subprocess
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    bt = os.path.join(os.path.expanduser("~"),
                      "workspace/toolshop/born-terminable/bt.py")
    sys.exit(subprocess.call([sys.executable, bt, "teardown", here]))
