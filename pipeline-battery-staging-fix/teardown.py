#!/usr/bin/env python3
"""Thin teardown wrapper for pipeline-battery-staging-fix.

Delegates to the born-terminable engine.
"""
import sys
from born_terminable.bt import teardown

if __name__ == "__main__":
    teardown("pipeline-battery-staging-fix")
    sys.exit(0)
