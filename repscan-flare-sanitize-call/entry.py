#!/usr/bin/env python3
"""
Deterministic flare call sanitizer.

Replaces repeated ad-hoc sanitization passes with a cacheable,
repeatable implementation using only Python standard library.
"""

import sys
import json
import re
from hashlib import sha256
from typing import Any, Dict


def sanitize_payload(payload: str) -> str:
    """Sanitize a call payload in a deterministic manner."""
    if not isinstance(payload, str):
        payload = str(payload)

    # 1. Replace control characters with space
    sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', ' ', payload)

    # 2. Normalize all whitespace to single spaces
    sanitized = re.sub(r'\s+', ' ', sanitized)

    # 3. Strip
    sanitized = sanitized.strip()

    return sanitized


def compute_fingerprint(text: str) -> str:
    """Compute stable short fingerprint."""
    return sha256(text.encode('utf-8')).hexdigest()[:16]


def main() -> None:
    # Read from stdin or first argument
    if len(sys.argv) > 1 and not sys.argv[1].strip().startswith('{'):
        input_text = sys.argv[1]
    else:
        input_text = sys.stdin.read()

    try:
        # Try to parse as JSON
        stripped = input_text.strip()
        if stripped.startswith('{'):
            data = json.loads(stripped)
            payload = data.get("payload", data)
        else:
            payload = stripped

        if isinstance(payload, dict):
            payload = json.dumps(payload, sort_keys=True)

        sanitized = sanitize_payload(payload)
        fingerprint = compute_fingerprint(sanitized)

        result: Dict[str, Any] = {
            "sanitized": sanitized,
            "fingerprint": fingerprint,
            "status": "ok"
        }

        print(json.dumps(result, indent=None))

    except Exception as e:
        error_result: Dict[str, Any] = {
            "status": "error",
            "message": str(e)
        }
        print(json.dumps(error_result))
        sys.exit(1)


if __name__ == "__main__":
    main()
