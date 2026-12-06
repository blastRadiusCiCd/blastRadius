#!/usr/bin/env python3
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def load_inventory(path: Path):
    if path.exists():
        with open(path) as f:
            return json.load(f)
    # Deterministic fallback for battery and first-run
    return {
        "sources": [
            {"name": "view_builder.py", "format": "prose", "consumed_by": "machine", "human_needed": False,
             "note": "Track B cleanup candidate"},
            {"name": "fingerprint_gate_scope.json", "format": "prose", "consumed_by": "machine", "human_needed": False,
             "note": "Track A scoping artifact"},
            {"name": "human_user_manual.md", "format": "prose", "consumed_by": "human", "human_needed": True},
            {"name": "audit_log.aql", "format": "aql", "consumed_by": "machine", "human_needed": False}
        ]
    }


def main():
    inventory_path = Path(sys.argv[1] if len(sys.argv) > 1 else "source_inventory.json")
    inventory = load_inventory(inventory_path)

    report = {
        "tool": "acl-aql-default-nonhuman-supplement",
        "rule": "DEFAULT FORMAT RULE (Robb 2026-12-04)",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dispositions": [],
        "summary": {
            "total_sources": 0,
            "converted_to_acl_aql": 0,
            "retained_as_prose": 0,
            "already_compliant": 0
        }
    }

    for src in inventory.get("sources", []):
        report["summary"]["total_sources"] += 1
        is_machine = src.get("consumed_by") == "machine"
        needs_human = src.get("human_needed", False)
        current = src.get("format", "unknown")

        if is_machine and not needs_human:
            if current in ("acl", "aql"):
                disposition = "already_compliant"
                report["summary"]["already_compliant"] += 1
            else:
                disposition = "convert"
                report["summary"]["converted_to_acl_aql"] += 1
            recommended = "ACL/AQL"
            justification = None
            promotion_path = "registrar/wrench (evidence + verdict required; no shortcut minting)"
        else:
            disposition = "retained_as_prose"
            recommended = "prose"
            justification = "Genuine human reader required"
            promotion_path = "prose home until properly promoted per rule 4"
            report["summary"]["retained_as_prose"] += 1

        report["dispositions"].append({
            "source": src["name"],
            "current_format": current,
            "recommended": recommended,
            "disposition": disposition,
            "justification": justification,
            "promotion_path": promotion_path,
            "note": src.get("note")
        })

    with open("disposition_report.json", "w") as f:
        json.dump(report, f, indent=2)

    Path("supplement_applied.marker").touch()

    print("acl-aql-default-nonhuman-supplement: applied")
    print(f"  Converted: {report['summary']['converted_to_acl_aql']}")
    print(f"  Retained prose: {report['summary']['retained_as_prose']}")
    print(f"  Already compliant: {report['summary']['already_compliant']}")


if __name__ == "__main__":
    main()
