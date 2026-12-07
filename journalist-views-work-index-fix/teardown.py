#!/usr/bin/env python3
"""teardown wrapper for journalist-views-work-index-fix — thin wrapper over bt.py"""

import sys
from bt import teardown

if __name__ == "__main__":
    teardown("journalist-views-work-index-fix")
    sys.exit(0)
