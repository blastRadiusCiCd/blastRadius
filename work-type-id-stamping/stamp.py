#!/usr/bin/env python3
"""
Deterministic work_type_id stamper.

Implements all stamping points and backfill logic from the tsb-manual-20261204161857
charter. Consumes mapping produced by the Work Type Index. Never guesses IDs.
Unknown kinds are stamped with work_type_id=0 and status=UNKNOWN.
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Any, Iterator


def load_mapping(path: Path) -> dict[str, int]:
    """Load the canonical kind-to-id mapping from the Work Type Index."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # Support both bare mapping and wrapped {"mapping": {...}} forms
    return data.get("mapping", data)


def get_kind(item: dict[str, Any]) -> str:
    """Extract kind using all known local vocabularies across subsystems."""
    for field in ("kind", "referral_kind", "type", "filename_kind"):
        value = item.get(field)
        if value and str(value).strip():
            return str(value).lower().strip()
    return "unknown"


def stamp_item(item: dict[str, Any], mapping: dict[str, int]) -> dict[str, Any]:
    """Return a copy of the item with work_type_id stamp applied.
    Original kind string is preserved beside the canonical ID.
    """
    item = dict(item)
    kind = get_kind(item)
    work_type_id = mapping.get(kind, mapping.get("unknown", 0))

    item["original_kind"] = kind
    item["work_type_id"] = work_type_id
    item["stamping_status"] = "UNKNOWN" if work_type_id == 0 else "stamped"

    return item


def process_jsonl(input_path: Path, mapping: dict[str, int]) -> Iterator[dict]:
    """Process a JSONL file line-by-line."""
    with open(input_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield stamp_item(json.loads(line), mapping)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Apply canonical work_type_id stamping per tsb-manual-20261204161857"
    )
    parser.add_argument(
        "--mapping",
        type=Path,
        required=True,
        help="Path to Work Type Index mapping JSON",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("-"),
        help="Input file (- for stdin). Supports JSON and JSONL.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("-"),
        help="Output file (- for stdout)",
    )
    args = parser.parse_args()

    mapping = load_mapping(args.mapping)

    if str(args.input) == "-":
        # stdin: treat as JSONL stream for maximum flexibility with backlog/queue
        items = []
        for raw_line in sys.stdin:
            stripped = raw_line.strip()
            if stripped:
                items.append(json.loads(stripped))
        if len(items) == 1:
            result = stamp_item(items[0], mapping)
        else:
            result = [stamp_item(item, mapping) for item in items]
    elif str(args.input).endswith(".jsonl"):
        result = list(process_jsonl(args.input, mapping))
    else:
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            result = [stamp_item(item, mapping) for item in data]
        else:
            result = stamp_item(data, mapping)

    if str(args.output) == "-":
        if isinstance(result, list):
            if str(args.input).endswith(".jsonl") or len(result) > 1:
                for item in result:
                    print(json.dumps(item))
            else:
                print(json.dumps(result[0], indent=2))
        else:
            print(json.dumps(result, indent=2))
    else:
        with open(args.output, "w", encoding="utf-8") as f:
            if str(args.output).endswith(".jsonl") and isinstance(result, list):
                for item in result:
                    f.write(json.dumps(item) + "\n")
            else:
                json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
