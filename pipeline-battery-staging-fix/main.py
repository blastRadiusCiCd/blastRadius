#!/usr/bin/env python3
"""Manifest entry point for pipeline-battery-staging-fix.

Delegates to the staging implementation and emits JSON report.
"""
import sys
import json
from pathlib import Path
import battery_staging


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"rc": 2, "error": "usage: python3 main.py <tool_dir>"}))
        sys.exit(2)

    tool_dir = Path(sys.argv[1])
    if not tool_dir.exists():
        print(json.dumps({"rc": 3, "error": "tool_dir not found"}))
        sys.exit(3)

    result = battery_staging.run_battery_in(tool_dir)
    result["green"] = battery_staging.battery_green(result)

    print(json.dumps(result, indent=2))

    if result["green"]:
        sys.exit(0)
    sys.exit(1)


if __name__ == "__main__":
    main()
