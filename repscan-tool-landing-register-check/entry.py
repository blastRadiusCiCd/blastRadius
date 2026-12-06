#!/usr/bin/env python3
"""Deterministic tool-landing-register-check.

Stdlib-only implementation that replaces repetitive manual verification
performed inside phone-side agent activity.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict


def check_registration(tool_name: str, landing_hash: str | None = None) -> Dict[str, Any]:
    registry_path = Path.home() / ".toolshop" / "registered_landings.json"

    if not registry_path.exists():
        return {
            "registered": False,
            "message": f"Registry not found at {registry_path}. Tool '{tool_name}' is not registered.",
            "confidence": 85
        }

    try:
        with open(registry_path, encoding="utf-8") as f:
            registry = json.load(f)

        entry = registry.get(tool_name)
        if not entry:
            return {
                "registered": False,
                "message": f"Tool '{tool_name}' is not present in registry.",
                "confidence": 90
            }

        registered = True
        if landing_hash and entry.get("hash") != landing_hash:
            registered = False

        return {
            "registered": registered,
            "message": f"Tool '{tool_name}' is {'registered' if registered else 'NOT registered'}.",
            "confidence": 95 if registered else 80
        }

    except Exception as exc:
        return {
            "registered": False,
            "message": f"Registry check failed: {exc}",
            "confidence": 40
        }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic tool landing register check"
    )
    parser.add_argument(
        "--tool-name", required=True, help="Name of the tool to check"
    )
    parser.add_argument(
        "--landing-hash",
        default=None,
        help="Optional landing hash to verify exact match",
    )
    parser.add_argument(
        "--format",
        choices=["json", "text"],
        default="json",
        help="Output format",
    )

    args = parser.parse_args()

    result = check_registration(args.tool_name, args.landing_hash)

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(result["message"])

    return 0 if result["registered"] else 1


if __name__ == "__main__":
    sys.exit(main())
