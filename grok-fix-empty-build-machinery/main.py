#!/usr/bin/env python3
"""Entry point for grok-fix-empty-build-machinery self-check."""
import sys
from pathlib import Path

from battery import run_battery


def self_check() -> int:
    print("=== grok-fix-empty-build-machinery self-check ===")
    run_battery()
    print("\nAll battery cases passed.")
    print("Components ready for adoption into toolshop_backlog.py:")
    print("  - assemble_criteria_loaded_packet")
    print("  - parse_sections (tolerant)")
    print("  - materialize_with_guard")
    print("\nEmpty-build root defect eliminated.")
    return 0


if __name__ == "__main__":
    sys.exit(self_check())
