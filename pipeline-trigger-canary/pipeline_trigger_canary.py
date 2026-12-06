#!/usr/bin/env python3
"""Pipeline trigger canary entry point.

Prints the exact canary line and exits 0. Stdlib only. Takes no
inputs, writes no files, and has no side effects.
"""
import sys

print("CANARY-OK pipeline-trigger-canary")
sys.exit(0)
