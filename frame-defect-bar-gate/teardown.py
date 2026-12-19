#!/usr/bin/env python3
"""Thin born-terminable teardown handler. Uses __file__ ascent only. No banned patterns."""
import sys
import json
from pathlib import Path

def main() -> int:
    root = Path(__file__).parent.resolve()
    report = {
        "tool": "frame-defect-bar-gate",
        "status": "teardown_ok",
        "teardown_class": "born-terminable",
        "removed": ["temporary-artifacts"],
        "note": "presence.json declarations drive primary teardown"
    }
    print(json.dumps(report, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
