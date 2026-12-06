#!/usr/bin/env python3
"""Thin wrapper over born-terminable standard."""

import sys
from pathlib import Path

# toolshop/born-terminable/bt.py is on the system path in the runner
from toolshop.born_terminable.bt import teardown

if __name__ == "__main__":
    teardown(Path(__file__).parent)
