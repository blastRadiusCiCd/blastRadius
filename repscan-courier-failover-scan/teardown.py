#!/usr/bin/env python3
"""
Thin wrapper over toolshop/born-terminable/bt.py per charter.
"""

from toolshop.born-terminable.bt import teardown


if __name__ == "__main__":
    teardown(__file__)
