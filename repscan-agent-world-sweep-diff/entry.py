import json
import sys
from typing import Any, Dict


def diff_value(before: Any, after: Any) -> Dict[str, Any]:
    """Compute a structured diff between two JSON-serializable values."""
    if before == after:
        return {}

    if type(before) is not type(after):
        return {
            "change": "type",
            "before_type": type(before).__name__,
            "after_type": type(after).__name__,
            "before": before,
            "after": after
        }

    if isinstance(before, dict):
        changes: Dict[str, Any] = {}
        all_keys = sorted(set(before.keys()) | set(after.keys()))
        for key in all_keys:
            if key not in before:
                changes[key] = {"added": after[key]}
            elif key not in after:
                changes[key] = {"removed": before[key]}
            else:
                sub = diff_value(before[key], after[key])
                if sub:
                    changes[key] = sub
        return {"nested": changes} if changes else {}

    if isinstance(before, list):
        return {
            "change": "list",
            "before": before,
            "after": after
        }

    return {
        "change": "value",
        "before": before,
        "after": after
    }


def main() -> None:
    try:
        with open("before.json", encoding="utf-8") as f:
            before = json.load(f)
        with open("after.json", encoding="utf-8") as f:
            after = json.load(f)
    except FileNotFoundError as e:
        print(f"Error: Missing input file {e.filename}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in input: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    diff = diff_value(before, after)
    result = {
        "diff": diff,
        "summary": {
            "has_changes": bool(diff),
            "changed": bool(diff)
        }
    }

    with open("diff.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print("repscan-agent-world-sweep-diff completed.")
    if result["summary"]["has_changes"]:
        print("Changes detected in agent world sweep.")
    else:
        print("No changes detected.")


if __name__ == "__main__":
    main()
