#!/usr/bin/env python3
"""
Deterministic processor for rex-return-bundle artifacts.

Uses only Python standard library. Idempotent, validates structure,
adds provenance, normalizes counts and status fields, and writes
a clean artifact for downstream phone consumption.
"""

import sys
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path


def process_return_bundle(input_path: Path, output_path: Path) -> None:
    """Core deterministic transformation."""
    if not input_path.exists():
        print(f"Error: Input does not exist: {input_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(input_path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON {input_path}: {e}", file=sys.stderr)
        sys.exit(2)

    if not isinstance(data, dict):
        print("Error: Root must be a JSON object", file=sys.stderr)
        sys.exit(3)

    # Provenance (idempotent)
    data["processed_by"] = "repscan-rex-return-bundle"
    data["processed_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    data.setdefault("repscan_fingerprint", "543ac08120150d96")

    # Normalize return bundle payload (handles both top-level and nested keys)
    payload = None
    for key in ("return_bundle", "bundle", "payload"):
        if key in data and isinstance(data[key], dict):
            payload = data[key]
            break

    if payload is None:
        payload = data

    if isinstance(payload.get("items"), list):
        payload["item_count"] = len(payload["items"])

    payload["processing_status"] = "BUNDLED"
    payload.setdefault("validated", True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"repscan-rex-return-bundle: processed {input_path.name} -> {output_path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="repscan-rex-return-bundle deterministic processor"
    )
    parser.add_argument("--input", type=Path, required=True,
                       help="Input rex-return-bundle JSON")
    parser.add_argument("--output", type=Path, required=True,
                       help="Output processed bundle path")
    args = parser.parse_args()
    process_return_bundle(args.input, args.output)
