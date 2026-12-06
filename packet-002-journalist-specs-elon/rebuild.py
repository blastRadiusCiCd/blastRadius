#!/usr/bin/env python3
"""Thin rebuild wrapper per born-terminable standard.

Delegates to the shared implementation in toolshop/born-terminable/bt.py.
"""

from toolshop.born_terminable.bt import rebuild


if __name__ == "__main__":
    rebuild("packet-002-journalist-specs-elon")
