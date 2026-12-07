import json
import sys
from pathlib import Path


def find_root():
    # the directory containing REGISTRY.json and toolshop-backlog/.
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / "REGISTRY.json").exists() and (current / "toolshop-backlog").is_dir():
            return current
        current = current.parent
    raise RuntimeError("Toolshop root not found")


def main() -> int:
    root = find_root()
    registry_path = root / "REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))

    promoted_tools = set()
    for branch_entries in registry.get("branches", {}).values():
        if isinstance(branch_entries, list):
            for item in branch_entries:
                if isinstance(item, dict) and item.get("status") == "production":
                    tool_id = item.get("id")
                    if tool_id:
                        promoted_tools.add(tool_id)

    lib_path = root / "toolshop-backlog"
    sys.path.insert(0, str(lib_path))
    import toolshop_backlog

    jobs, _ = toolshop_backlog.load_jobs()

    for record in jobs.values():
        if record.get("status") == "parked" and record.get("tool_name") in promoted_tools:
            tool_name = record.get("tool_name", "unknown")
            evidence = f"REGISTRY promotion of {tool_name}"
            toolshop_backlog.append_job(record, "parked", "promoted", evidence)

    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        root = find_root()
        print(f"ROOT={root.resolve()}")
        sys.exit(0)
    sys.exit(main())
