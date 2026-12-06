#!/usr/bin/env python3
"""
repscan-pen-drain-manifest-append

Appends entries from a pen drain file (JSONL) to a manifest file (JSONL),
ensuring idempotency by skipping entries with duplicate 'id' fields.
Uses only Python standard library.
"""

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Append pen drain entries to manifest (idempotent)"
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="Path to the target manifest JSONL file",
    )
    parser.add_argument(
        "--drain",
        type=Path,
        required=True,
        help="Path to the pen drain JSONL file",
    )
    args = parser.parse_args()

    if not args.drain.exists():
        print("No drain file found, nothing to append.", file=sys.stderr)
        print('{"items_appended":0,"final_count":0}')
        return

    # Read drain items
    drain_items = []
    with open(args.drain, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                drain_items.append(json.loads(line))

    if not drain_items:
        print("Drain file is empty.")
        print('{"items_appended":0,"final_count":0}')
        return

    # Read existing manifest
    manifest_items = []
    existing_ids = set()
    if args.manifest.exists():
        with open(args.manifest, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    item = json.loads(line)
                    manifest_items.append(item)
                    if "id" in item and item["id"] is not None:
                        existing_ids.add(item["id"])

    # Append only new items
    appended = 0
    for item in drain_items:
        item_id = item.get("id")
        if item_id is None or item_id not in existing_ids:
            manifest_items.append(item)
            if item_id is not None:
                existing_ids.add(item_id)
            appended += 1

    # Write updated manifest (atomic style via parent mkdir)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with open(args.manifest, "w", encoding="utf-8") as f:
        for item in manifest_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    final_count = len(manifest_items)
    print(f"Successfully appended {appended} new item(s) to manifest.")
    print(f"Manifest now contains {final_count} total entries.")
    print(f'{{"items_appended":{appended},"final_count":{final_count}}}')


if __name__ == "__main__":
    main()
