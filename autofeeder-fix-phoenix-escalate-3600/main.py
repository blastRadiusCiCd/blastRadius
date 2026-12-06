#!/usr/bin/env python3
"""
Autofeeder tool: fix-phoenix-escalate-3600

Implements AF-FIX-4 by updating PHOENIX_ESCALATE_S default from 86400s
to 3600s for JUDGMENT-marker items. Records S12. Stdlib only.
"""

import sys
import json
from pathlib import Path
from typing import Any, Dict, List, Union


def is_judgment_marker(item: Dict[str, Any]) -> bool:
    """Return True if item carries a JUDGMENT marker."""
    subject = str(item.get("subject", "")).upper()
    kind = str(item.get("kind", "")).upper()
    marker = str(item.get("marker", "")).upper()
    tags = [str(t).upper() for t in item.get("tags", [])]

    return (
        "JUDGMENT-MARKER" in subject
        or "JUDGMENT" in kind
        or marker in ("JUDGMENT", "JUDGMENT-MARKER")
        or any("JUDGMENT" in t for t in tags)
    )


def process_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """Apply AF-FIX-4 if item is a JUDGMENT marker."""
    item = dict(item)  # shallow copy

    if is_judgment_marker(item):
        current = item.get("PHOENIX_ESCALATE_S")
        if current in (None, 86400, "86400"):
            item["PHOENIX_ESCALATE_S"] = 3600
            item["S12_recorded"] = True
            item["fix_applied"] = "AF-FIX-4: PHOENIX_ESCALATE_S=3600"
            item["fix_timestamp"] = "2026-12-05"

    return item


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        input_path = Path(sys.argv[1])
        with open(input_path, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    if not isinstance(data, list):
        data = [data]

    updated_items = [process_item(item) for item in data]
    modified_count = sum(
        1 for item in updated_items if item.get("fix_applied")
    )

    result = {
        "updated_items": updated_items,
        "report": {
            "items_processed": len(updated_items),
            "items_modified": modified_count,
            "action": "PHOENIX_ESCALATE_S default changed 86400→3600 for JUDGMENT-marker items",
            "record": "S12",
            "status": "complete",
            "charter": "tsb-ladder-autofeeder-fix-phoenix-escalate-3600"
        }
    }

    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
