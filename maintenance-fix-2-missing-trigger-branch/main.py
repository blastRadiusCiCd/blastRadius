#!/usr/bin/env python3
"""Entry point for maintenance-fix-2-missing-trigger-branch.

Constructs a wire manifest that triggers GRT-013 missing_trigger, drives it
through Episode.run(), and logs the path taken. Creates parent directory for
the output log to satisfy the sandboxed tool_invokable case."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maintenance_actor import Episode


def main():
    manifest = {
        "type": "wire",
        "capability": None,
        "trigger": None,
        "repair_code": "GRT-013",
        "kind": "wire",
        "source": "manifest"
    }

    test_manifest = Path("test_wire_manifest.json")
    test_manifest.write_text(json.dumps(manifest, indent=2))

    episode = Episode(test_manifest)
    result = episode.run()

    log_path = Path("maintenance-fix-2.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(episode.get_log() + f"\n\nFinal result: {result}\n")

    print("Tool invoked successfully.")
    print(f"Branch taken: {result}")
    print(episode.get_log())


if __name__ == "__main__":
    main()
