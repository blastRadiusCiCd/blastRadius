#!/usr/bin/env python3
"""Thin wrapper over born-terminable for arch-index-gitops teardown."""

from toolshop.born_terminable.bt import teardown

if __name__ == "__main__":
    teardown("arch-index-gitops")
