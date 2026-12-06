#!/usr/bin/env python3
"""Enforces voting-no-fallback-rule.

Validates that the routing index does not assign fallback seats to voting
work types. Each designated voter's ballot must remain strictly independent;
no substitution or fallback is permitted. Incomplete ballots park and resume
exactly as implemented in vote-005.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def load_routing_index(path: Path) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def find_violations(config: Dict[str, Any]) -> List[str]:
    violations: List[str] = []

    # Check generic fallback routes (Elon→Cami must exclude voting)
    for route in config.get("fallback_routes", []):
        if (route.get("primary") == "Elon" and
                route.get("fallback") == "Cami"):

            applies = route.get("applies_to", ["*"])
            excludes = route.get("excludes", [])

            applies_to_voting = "*" in applies or "voting" in applies
            explicitly_excluded = "voting" in excludes

            if applies_to_voting and not explicitly_excluded:
                violations.append(
                    f"Fallback route {route.get('primary')}→{route.get('fallback')} "
                    f"applies to voting (applies_to={applies}, excludes={excludes}). "
                    "The fallback row MUST carry an applies-to that EXCLUDES voting."
                )

    # Check explicit per-work-type configuration
    for wt in config.get("work_types", []):
        if wt.get("type") == "voting" and wt.get("has_fallback", False):
            violations.append(
                "Voting work type has has_fallback=True. "
                "Ballots must park on rate-limit/timeout/actor-down; never substitute."
            )

    return violations


def main() -> None:
    if len(sys.argv) > 1:
        routing_path = Path(sys.argv[1])
    else:
        routing_path = Path("routing-index.json")

    if not routing_path.exists():
        print(f"Error: routing index not found at {routing_path}", file=sys.stderr)
        sys.exit(2)

    config = load_routing_index(routing_path)
    violations = find_violations(config)

    report = {
        "rule": "voting-no-fallback-rule",
        "compliant": len(violations) == 0,
        "violations": violations,
        "checked_at": datetime.utcnow().isoformat() + "Z",
        "source": str(routing_path)
    }

    report_path = Path("compliance-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    if violations:
        print("FAIL: voting-no-fallback-rule violations detected", file=sys.stderr)
        for v in violations:
            print(f"  • {v}", file=sys.stderr)
        sys.exit(1)

    print("PASS: voting-no-fallback-rule satisfied — no fallback permitted for voting ballots.")
    sys.exit(0)


if __name__ == "__main__":
    main()
