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

TOOL_NAME = "grok-fix-artifact-overrides"

BASE_ARTIFACTS = [
    {
        "id": "tool-tree",
        "kind": "directory",
        "path": "{toolshop}/" + TOOL_NAME,
        "own": True,
        "teardown": "remove",
        "rebuild": {"method": "payload"},
        "state_class": "disposable",
        "note": "the tool's own payload tree"
    },
    {
        "id": "registry-entry",
        "kind": "shared_entry",
        "path": "{toolshop}/REGISTRY.json",
        "own": False,
        "teardown": "leave-inert",
        "rebuild": {"method": "none"},
        "state_class": "rides_along",
        "note": "the toolshop REGISTRY.json entry for this tool; owned by the promotion pipeline"
    },
    {
        "id": "home-projection",
        "kind": "directory",
        "path": "{home}/workspace/toolshop/" + TOOL_NAME,
        "own": False,
        "teardown": "leave-inert",
        "rebuild": {"method": "payload"},
        "state_class": "rides_along",
        "note": "home-node projection of the tool tree, delivered by factory sync"
    }
]

def validate_artifacts(artifacts, enums):
    """Validate per spec. Returns (success, error_message)."""
    seen_ids = set()
    for art in artifacts:
        if not isinstance(art, dict) or "id" not in art:
            return False, "artifact missing id"
        aid = art["id"]
        if aid in seen_ids:
            return False, f"duplicate id: {aid}"
        seen_ids.add(aid)
        expected_keys = {"id", "kind", "path", "own", "teardown", "rebuild", "state_class", "note"}
        if art.get("teardown") == "archive":
            expected_keys.add("archive_to")
        actual_keys = set(art.keys())
        if actual_keys != expected_keys:
            return False, f"incorrect keys for {aid}: {sorted(actual_keys)} != {sorted(expected_keys)}"
        if art["kind"] not in enums["kinds"]:
            return False, f"invalid kind {art['kind']} for {aid}"
        if art["teardown"] not in enums["teardowns"]:
            return False, f"invalid teardown {art['teardown']} for {aid}"
        if art["rebuild"].get("method") not in enums["rebuild_methods"]:
            return False, f"invalid rebuild method for {aid}"
        if art["state_class"] not in enums["state_classes"]:
            return False, f"invalid state_class {art['state_class']} for {aid}"
        if not art.get("own") and art.get("teardown") != "leave-inert":
            return False, f"own=false artifact must have teardown=leave-inert: {aid}"
    return True, None

def main():
    enums = get_live_enums()
    if len(sys.argv) > 1:
        try:
            overrides_path = Path(sys.argv[1])
            if overrides_path.is_file():
                overrides = json.loads(overrides_path.read_text(encoding="utf-8"))
            else:
                overrides = []
        except Exception as e:
            print(f"Error reading overrides: {e}", file=sys.stderr)
            return 1
    else:
        overrides = []
    if not isinstance(overrides, list):
        overrides = []
    artifacts = [dict(a) for a in BASE_ARTIFACTS]
    base_by_id = {a["id"]: i for i, a in enumerate(artifacts)}
    for ov in overrides:
        if not isinstance(ov, dict) or "id" not in ov:
            continue
        oid = ov["id"]
        ov_copy = dict(ov)
        if oid in base_by_id:
            artifacts[base_by_id[oid]] = ov_copy
        else:
            artifacts.append(ov_copy)
    valid, err = validate_artifacts(artifacts, enums)
    if not valid:
        print(f"Validation failed: {err}", file=sys.stderr)
        return 1
    output = {
        "tool": TOOL_NAME,
        "artifacts": artifacts
    }
    out_path = Path(__file__).parent / "presence-artifacts.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    return 0

if __name__ == "__main__":
    sys.exit(main())
