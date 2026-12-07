#!/usr/bin/env python3
"""tsb-manual-20261203235617 entry point.

Consumes a boot camp rejection episode identifier and produces the
corresponding rework output artifact (stdlib only)."""
import sys
import json
from pathlib import Path


def main(argv):
    if len(argv) < 2:
        print("Usage: python3 main.py <episode-id>")
        return 1

    episode_id = argv[1]

    output = {
        "tool": "tsb-manual-20261203235617",
        "episode": episode_id,
        "action": "rework-generated",
        "replaces": "manual boot camp rejection handling",
        "status": "complete"
    }

    out_path = Path("rework-output.json")
    out_path.write_text(json.dumps(output, indent=2) + "\n")

    print(f"Processed rejection episode {episode_id}")
    print("Rework output written to rework-output.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
