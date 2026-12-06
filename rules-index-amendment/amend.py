#!/usr/bin/env python3
"""rules-index-amendment entrypoint.

Implements the 2026-12-04 Robb ruling: charters must contain only a pointer
to the rules index instead of embedding rule text. Emits the canonical
rule record for the stamping rule (first record in the index).
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict


def amend_charter(charter_text: str, actor_id: str = "rules-index-amendment-creator") -> str:
    """Replace any rule-copying section with the canonical pointer text."""
    lines = charter_text.splitlines()
    amended: list[str] = []
    in_old_rules = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("## Rules", "## Rule", "Rules:", "Rule:")) or "copying" in stripped.lower():
            if not in_old_rules:
                amended.extend([
                    "## Rules",
                    "",
                    f"Rules: read from the rules index before creating work.",
                    f"Use the actor-ID view with parameter '{actor_id}' to obtain exactly the rules that bind this actor/function.",
                    "",
                    "Decision-path enforcement reads the index directly (never a stale view).",
                    "A rule that exists only in a charter or only in code is a coverage-checker finding.",
                    ""
                ])
                in_old_rules = True
            continue

        if in_old_rules and stripped.startswith("#"):
            in_old_rules = False

        if not in_old_rules:
            amended.append(line)

    return "\n".join(amended)


def generate_rule_record() -> Dict:
    """Return the first rules-index record (stamping rule)."""
    return {
        "rule_id": "stamping-rule-001",
        "class": "stamping-rule",
        "text": "Each creator charter carries only a POINTER to the rules index. The actor-ID view (one parameter = actor ID) returns exactly the rules binding that actor. Decision-path enforcement reads the index directly. A rule that exists only in a charter or only in code is a coverage-checker finding.",
        "applies_to": ["function:creator", "work-type:tool-build", "actor:*"],
        "effective_from": datetime.now(timezone.utc).isoformat(),
        "source": "robb-ruling-2026-12-04-rules-index",
        "supersedes": "tsb-manual-20261204162251"
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply rules-index amendment deterministically")
    parser.add_argument("charter", type=Path, help="Input charter.md to amend")
    parser.add_argument("--output", type=Path, default=Path("amended-charter.md"),
                       help="Output amended charter")
    parser.add_argument("--record", type=Path, default=Path("rule-record.json"),
                       help="Output rule record")
    args = parser.parse_args()

    if not args.charter.exists():
        print(f"Error: {args.charter} not found", file=sys.stderr)
        sys.exit(1)

    charter_text = args.charter.read_text(encoding="utf-8")
    amended_text = amend_charter(charter_text)

    args.output.write_text(amended_text, encoding="utf-8")
    record = generate_rule_record()
    args.record.write_text(json.dumps(record, indent=2), encoding="utf-8")

    print("rules-index-amendment: applied successfully")
    print(f"  Amended charter → {args.output}")
    print(f"  Rule record     → {args.record}")


if __name__ == "__main__":
    main()
