#!/usr/bin/env python3
"""sanity.py - trivial zero-risk proof payload for the job runner.

Prints a few lines and checks basic interpreter sanity. No network,
no files written outside the working directory, no inputs.
"""
import platform
import sys

def main():
    print("sanity payload running")
    print(f"python {sys.version.split()[0]} on {platform.system()}")
    total = sum(range(101))
    assert total == 5050, total
    print(f"sum 0..100 = {total} (expected 5050)")
    print("sanity OK")
    return 0

if __name__ == "__main__":
    sys.exit(main())
