#!/usr/bin/env python3
"""Entry point for repscan-rex-return-file.

Accepts a *-RETURN.txt artifact, validates it, and emits a structured
intake record. Uses only Python standard library.
"""

import sys
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 entry.py <path-to-return-file>", file=sys.stderr)
        sys.exit(1)

    return_file = Path(sys.argv[1]).resolve()

    if not return_file.is_file():
        print(f"Error: Not a valid file: {return_file}", file=sys.stderr)
        sys.exit(2)

    try:
        content = return_file.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(3)

    record = {
        "kind": "intake",
        "subject": "rex-return-file",
        "fingerprint": "4e3e3702b07d8798",
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "source_file": return_file.name,
        "content_length": len(content),
        "content_preview": content[:400] + ("..." if len(content) > 400 else ""),
        "status": "processed",
        "tool": "repscan-rex-return-file"
    }

    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
