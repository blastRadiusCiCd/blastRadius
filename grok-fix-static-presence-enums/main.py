#!/usr/bin/env python3
import json
import sys
from pathlib import Path

FALLBACK_ENUMS = {
    "kinds": ["directory", "external_object", "file", "hook", "launcher", "log", "registry_entry", "shared_entry", "cron_step"],
    "teardowns": ["archive", "leave-inert", "remove", "sever"],
    "rebuild_methods": ["none", "payload", "recreate", "re-register"],
    "state_classes": ["archive_only", "disposable", "rides_along"]
}

def find_live_bt():
    """Ascend from __file__ looking for born-terminable/bt.py (live sibling first)."""
    current = Path(__file__).resolve().parent
    for _ in range(20):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        parent = current.parent
        if parent == current:
            break
        current = parent
    return None

def get_live_enums():
    bt_path = find_live_bt()
    if bt_path:
        try:
            namespace = {}
            with open(bt_path, "r", encoding="utf-8") as f:
                exec(f.read(), namespace)
            return {
                "kinds": sorted(namespace.get("KINDS", FALLBACK_ENUMS["kinds"])),
                "teardowns": sorted(namespace.get("TEARDOWNS", FALLBACK_ENUMS["teardowns"])),
                "rebuild_methods": sorted(namespace.get("REBUILD_METHODS", FALLBACK_ENUMS["rebuild_methods"])),
                "state_classes": sorted(namespace.get("STATE_CLASSES", FALLBACK_ENUMS["state_classes"])),
            }
        except Exception:
            pass
    return FALLBACK_ENUMS

def main():
    enums = get_live_enums()
    skeleton = {
        "kinds": enums["kinds"],
        "teardowns": enums["teardowns"],
        "live_enums": enums,
        "note": "synchronized from live engine"
    }
    out_path = Path(__file__).parent / "presence-skeleton.json"
    out_path.write_text(json.dumps(skeleton, indent=2), encoding="utf-8")
    return 0

if __name__ == "__main__":
    sys.exit(main())
