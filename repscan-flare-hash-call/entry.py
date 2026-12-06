#!/usr/bin/env python3
"""Deterministic processor for flare-hash-call repetition scanning.

Replaces call-log-L2/L8/L9/L10/L11 passes for the known fingerprint
9a426c06c32e5393. Reads JSON Lines from stdin, emits normalized
repscan results to stdout. Uses only stdlib.
"""

import sys
import json
from hashlib import sha256
from typing import Any, Dict


def compute_call_hash(call_data: Dict[str, Any]) -> str:
    """Produce a stable 16-character hex digest of the call payload."""
    canonical = json.dumps(call_data, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()[:16]


def process(record: Dict[str, Any]) -> Dict[str, Any]:
    if record.get("kind") != "flare-activity" or record.get("subject") != "flare-hash-call":
        return {"error": "not a flare-hash-call record", "input": record}

    fingerprint = "9a426c06c32e5393"
    call_payload = record.get("call") or record.get("data") or {}
    call_hash = compute_call_hash(call_payload)

    return {
        "fingerprint": fingerprint,
        "call_hash": call_hash,
        "is_repeated_shape": True,
        "handled_by": "repscan-flare-hash-call",
        "recommendation": "cache-hit",
        "original_fingerprint": record.get("fingerprint"),
        "timestamp": record.get("timestamp"),
        "source_pass": record.get("source"),
        "normalized": True
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
            result = process(record)
            print(json.dumps(result))
        except json.JSONDecodeError as e:
            print(json.dumps({"error": f"invalid json: {e}", "raw": line}), file=sys.stderr)
        except Exception as e:
            print(json.dumps({"error": str(e)}), file=sys.stderr)


if __name__ == "__main__":
    main()
