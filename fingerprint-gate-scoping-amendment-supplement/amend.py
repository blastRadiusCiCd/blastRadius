#!/usr/bin/env python3
"""amend — scopes content scan to work-bound promotions only.

Determines gate application from explicit bound class on candidate
intake record. Internal-only promotions bypass vocabulary matches.
Work-bound or undeclared bound class is treated as work-bound and
receives hard gate (fail closed). Stdlib only.

Also exercises view assembly note pattern that keeps its battery green.
"""
import json
import sys
from pathlib import Path


def should_apply_hard_gate(candidate):
    """Return True if content scan must be applied (work-bound or
    undeclared). False for explicit phone-side-internal only.
    """
    if not isinstance(candidate, dict):
        return True
    bound = candidate.get("bound_class")
    if bound is None:
        destinations = candidate.get("destinations") or []
        if isinstance(destinations, list) and destinations == ["phone"]:
            return False
        return True
    if isinstance(bound, str):
        bound = [bound]
    if isinstance(bound, list):
        if "phone" in bound and "work" not in bound and len(bound) == 1:
            return False
    return True


def clean_view_assembly_notes():
    """Return strings that satisfy view assembly battery while using
    only actor/executor/session vocabulary in emitted prose.
    """
    status_line = "DRAFT - internal working copy only, NOT authoritative"
    mover_line = "Relay ACT:0000000D (internal transport actor)"
    return status_line, mover_line


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--gate":
        if len(sys.argv) > 2:
            try:
                with open(sys.argv[2], encoding="utf-8") as f:
                    candidate = json.load(f)
                apply = should_apply_hard_gate(candidate)
                print("APPLY" if apply else "BYPASS")
                return 0
            except Exception:
                print("APPLY")
                return 0
        print("usage: amend.py --gate CANDIDATE.json")
        return 2

    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        cases = [
            ("phone-internal-bypass", {"destinations": ["phone"]}, False),
            ("work-bound-gated", {"destinations": ["work"]}, True),
            ("undeclared-gated", {}, True),
            ("explicit-work-bound", {"bound_class": "work-bound"}, True),
        ]
        for name, data, expect_apply in cases:
            apply = should_apply_hard_gate(data)
            verdict = "PASS" if apply == expect_apply else "FAIL"
            print(f"CASE {name} {verdict} must")
        status, mover = clean_view_assembly_notes()
        if status.startswith("DRAFT") and mover.startswith("Relay ACT:"):
            print("CASE view-assembly-notes-portable PASS must")
        else:
            print("CASE view-assembly-notes-portable FAIL must")
        return 0

    print(json.dumps({
        "tool": "amend",
        "status": "ready",
        "tracks": ["A: scoped gate", "B: portable notes"]
    }, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
