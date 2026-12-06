#!/usr/bin/env python3
"""Thin rebuild wrapper for pipeline-battery-staging-fix.

Delegates to the born-terminable engine.
"""
import sys
from born_terminable.bt import rebuild

if __name__ == "__main__":
    rebuild("pipeline-battery-staging-fix")
    sys.exit(0)
