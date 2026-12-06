#!/usr/bin/env python3
"""finalize.py — deterministic final-name decision for the auditor
findings register tool.

Replaces all future manual naming decisions. The chosen name is
'bundlore' (bundle + lore): it bundles auditor findings, scan/weigh-in
returns, and build-quality records into owned work packages.
"""
from pathlib import Path
import sys


def main():
    final_name = "bundlore"
    print(f"FINAL-NAME: {final_name}")

    output_file = Path("~/workspace/findings-register-final-name.txt").expanduser()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(f"{final_name}\n", encoding="utf-8")
    print(f"Decision recorded at {output_file}")


if __name__ == "__main__":
    main()
    sys.exit(0)
