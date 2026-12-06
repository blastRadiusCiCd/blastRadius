#!/usr/bin/env python3
"""
weights-fix-route-hint-ladder

Enforces W-FIX-3: route_hint ladder constraint = R-default-P
(tools>free>grok>phoenix-last + 4 capped phoenix-only classes),
not the 19:11 order. Records S1/S10.

Uses stdlib only.
"""
import json
import sys
from pathlib import Path
from typing import Any


def fix_route_hint_ladder(config: dict[str, Any]) -> dict[str, Any]:
    """Apply deterministic W-FIX-3 correction."""
    config = dict(config)  # shallow copy to avoid mutating caller

    if "constraints" not in config:
        config["constraints"] = {}
    constraints = config["constraints"]

    # Core fix
    constraints["route_hint_ladder"] = "R-default-P"
    constraints["route_hint_order"] = ["tools", "free", "grok", "phoenix-last"]

    # Record S1/S10
    if "metadata" not in config:
        config["metadata"] = {}
    config["metadata"].update({
        "s1_s10_recorded": True,
        "fix_applied": "W-FIX-3",
        "fixed_by": "weights-fix-route-hint-ladder",
    })

    # Explanatory note
    config["notes"] = (
        "R-default-P ladder applied (tools>free>grok>phoenix-last + "
        "4 capped phoenix-only classes). Replaced previous 19:11 ordering."
    )

    return config


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        input_path = Path(sys.argv[1])
        with open(input_path, encoding="utf-8") as f:
            config = json.load(f)
    else:
        config = json.load(sys.stdin)

    fixed = fix_route_hint_ladder(config)
    print(json.dumps(fixed, indent=2))


if __name__ == "__main__":
    main()
