#!/usr/bin/env python3
"""
Thin teardown wrapper over toolshop/born-terminable/bt.py per standard.
"""

from toolshop.born_terminable.bt import teardown

if __name__ == "__main__":
    teardown(__file__)
