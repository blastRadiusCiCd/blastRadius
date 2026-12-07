#!/usr/bin/env python3
"""Entry point for repscan-flare-hash-call. stdlib only."""
import sys
import json
import hashlib
from pathlib import Path


def main(argv):
    if len(argv) < 2 or not argv[1].strip():
        call_context = "unknown-context"
    else:
        call_context = argv[1].strip()

    fingerprint = hashlib.sha256(
        call_context.encode("utf-8")
    ).hexdigest()[:16]

    record = {
        "kind": "repscan-flare-hash-call",
        "subject": call_context,
        "fingerprint": fingerprint,
        "normalized": True
    }

    out_path = Path("flare-hash-result.json")
    out_path.write_text(json.dumps(record, indent=2), encoding="utf-8")

    print(json.dumps(record))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
