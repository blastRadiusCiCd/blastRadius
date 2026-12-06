import json
import sys
from pathlib import Path


def main():
    previous_path = Path("previous.list")
    current_path = Path("current.list")

    if not previous_path.exists():
        print("Error: previous.list not found", file=sys.stderr)
        sys.exit(1)
    if not current_path.exists():
        print("Error: current.list not found", file=sys.stderr)
        sys.exit(1)

    with open(previous_path, "r", encoding="utf-8") as f:
        previous = {line.strip() for line in f if line.strip()}

    with open(current_path, "r", encoding="utf-8") as f:
        current = {line.strip() for line in f if line.strip()}

    added = sorted(current - previous)
    removed = sorted(previous - current)

    diff = {
        "added": added,
        "removed": removed,
        "stats": {
            "previous_count": len(previous),
            "current_count": len(current),
            "added_count": len(added),
            "removed_count": len(removed)
        }
    }

    with open("diff.json", "w", encoding="utf-8") as f:
        json.dump(diff, f, indent=2, ensure_ascii=False)

    with open("summary.txt", "w", encoding="utf-8") as f:
        f.write("=== Pen Drive List Diff ===\n\n")
        f.write(f"Previous: {len(previous)} items\n")
        f.write(f"Current : {len(current)} items\n")
        f.write(f"Added   : {len(added)} items\n")
        f.write(f"Removed : {len(removed)} items\n\n")

        if added:
            f.write("ADDED FILES:\n")
            for item in added:
                f.write(f"  + {item}\n")
            f.write("\n")

        if removed:
            f.write("REMOVED FILES:\n")
            for item in removed:
                f.write(f"  - {item}\n")

    print(f"repscan-pen-drive-list-diff: {len(added)} added, {len(removed)} removed.")


if __name__ == "__main__":
    main()
