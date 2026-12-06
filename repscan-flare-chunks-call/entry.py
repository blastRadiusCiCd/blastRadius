#!/usr/bin/env python3
"""
repscan-flare-chunks-call entry point.

Deterministic processor for FLARE chunks-call activity.
Uses only Python standard library as required by the charter.
"""

import sys
import json
from typing import Any, Dict


def process_flare_chunks_call(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Core deterministic logic for flare-chunks-call events."""
    if not isinstance(payload, dict):
        return {"error": "Input must be a JSON object"}

    if payload.get("subject") != "flare-chunks-call":
        return {
            "error": "Invalid subject: expected 'flare-chunks-call'",
            "received": payload.get("subject")
        }

    chunks = payload.get("chunks", [])
    if not isinstance(chunks, list):
        chunks = []

    call_id = payload.get("call_id") or payload.get("id") or "unknown"
    fingerprint = payload.get("fingerprint", "ba7dcca94c61a5cb")

    total_bytes = sum(
        chunk.get("size", 0)
        for chunk in chunks
        if isinstance(chunk, dict)
    )

    cache_key = f"flare:chunks:{call_id}:{fingerprint}"

    return {
        "success": True,
        "tool": "repscan-flare-chunks-call",
        "call_id": str(call_id),
        "chunk_count": len(chunks),
        "total_bytes": total_bytes,
        "fingerprint": fingerprint,
        "cache_key": cache_key,
        "action": "cached" if payload.get("cache_hit", True) else "processed",
        "replaces": "repeated call-log passes"
    }


def main() -> None:
    """Read JSON from stdin and emit processed result."""
    try:
        payload = json.load(sys.stdin)
        result = process_flare_chunks_call(payload)
        json.dump(result, sys.stdout, indent=2)
        print()
    except json.JSONDecodeError:
        error_result = {"error": "Invalid JSON input"}
        json.dump(error_result, sys.stdout, indent=2)
        print()
        sys.exit(1)
    except Exception as e:
        error_result = {"error": f"Processing failed: {str(e)}"}
        json.dump(error_result, sys.stdout, indent=2)
        print()
        sys.exit(1)


if __name__ == "__main__":
    main()
