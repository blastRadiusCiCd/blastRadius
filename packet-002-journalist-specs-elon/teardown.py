#!/usr/bin/env python3
"""Thin teardown wrapper per born-terminable standard.

Delegates to the shared implementation in toolshop/born-terminable/bt.py.
"""

from toolshop.born_terminable.bt import teardown


if __name__ == "__main__":
    teardown("packet-002-journalist-specs-elon")
