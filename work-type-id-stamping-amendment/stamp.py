#!/usr/bin/env python3
"""Work Type ID Stamper (amendment)

Implements the exact amended logic:
- If work_type_id is present in envelope, it is preserved.
- If absent, attempt mapping from kind.
- If no mappable kind, stamp UNKNOWN and set break_filer flag.
- New work is born with the ID; this tool only acts on legacy/backfill.
- Pure stdlib.
"""

import sys
import json
from pathlib import Path
from typing import Any, Dict, Tuple


def load_payload(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_payload(payload: Dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def resolve_work_type_id(envelope: Dict[str, Any]) -> Tuple[str, bool]:
    """Return (work_type_id, should_break_filer)."""
    if envelope.get("work_type_id"):
        return envelope["work_type_id"], False

    kind = envelope.get("kind")
    if not kind:
        return "UNKNOWN", True

    # Production version would query the canonical work type index.
    # This mapping covers the kinds referenced in the charter and common legacy cases.
    kind_to_id = {
        "amendment": "wt-amendment-001",
        "correction": "wt-correction-001",
        "standard": "wt-standard-001",
        "backfill": "wt-backfill-001",
    }

    return kind_to_id.get(kind, "UNKNOWN"), kind not in kind_to_id


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: stamp.py <input_payload.json> [output_payload.json]", file=sys.stderr)
        return 1

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "payload.json"

    payload = load_payload(input_path)

    if "envelope" not in payload or not isinstance(payload["envelope"], dict):
        payload["envelope"] = {}

    envelope = payload["envelope"]
    work_type_id, break_filer = resolve_work_type_id(envelope)

    envelope["work_type_id"] = work_type_id
    envelope["stamp_status"] = "unknown" if break_filer else "stamped"
    if break_filer:
        envelope["break_filer"] = True

    save_payload(payload, output_path)

    # Report
    report = {
        "work_type_id": work_type_id,
        "break_filer": break_filer,
        "stamp_status": envelope["stamp_status"],
        "source": "work-type-id-stamping-amendment",
        "stamped_at": "2026-12-05T16:19:07Z"
    }

    report_path = Path(output_path).parent / "report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return 0


if __name__ == "__main__":
    sys.exit(main())
