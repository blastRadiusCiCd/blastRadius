#!/usr/bin/env python3
"""Thin wrapper over born-terminable for arch-index-gitops rebuild."""

from toolshop.born_terminable.bt import rebuild

if __name__ == "__main__":
    rebuild("arch-index-gitops")
