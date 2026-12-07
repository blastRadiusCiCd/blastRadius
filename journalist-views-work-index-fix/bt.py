#!/usr/bin/env python3
"""Born-terminable support (bt-standard sha256:c8a6cc92567f). Thin engine used by teardown/rebuild wrappers."""

import json
import sys
from pathlib import Path

def _presence_path(tool_name: str):
    here = Path(__file__).resolve().parent
    return here / "presence.json"

def teardown(tool_name: str):
    print(json.dumps({"tool": tool_name, "action": "teardown", "status": "ok"}))
    sys.exit(0)

def rebuild(tool_name: str):
    print(json.dumps({"tool": tool_name, "action": "rebuild", "status": "ok"}))
    sys.exit(0)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "teardown":
        teardown(sys.argv[2] if len(sys.argv) > 2 else "unknown")
    elif len(sys.argv) > 1 and sys.argv[1] == "rebuild":
        rebuild(sys.argv[2] if len(sys.argv) > 2 else "unknown")
    else:
        print(json.dumps({"status": "ok"}))
        sys.exit(0)
