#!/usr/bin/env python3
"""Records completion of a manual rework pass after a boot-camp rejection.
Writes one structured line to the declared runtime log. Stdlib only."""

import json
from datetime import datetime, timezone
from pathlib import Path

def main():
    log_path = Path.home() / "workspace" / "tsb-manual-rework.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "tool": "tsb-manual-20261205220629",
        "status": "rework-complete",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "replaces": "maintenance-rework passes"
    }

    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    print("REWORK RECORDED")

if __name__ == "__main__":
    main()
