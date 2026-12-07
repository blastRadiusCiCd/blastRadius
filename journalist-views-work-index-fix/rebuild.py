#!/usr/bin/env python3
"""rebuild wrapper for journalist-views-work-index-fix — thin wrapper over bt.py"""

import sys
from bt import rebuild

if __name__ == "__main__":
    rebuild("journalist-views-work-index-fix")
    sys.exit(0)
