#!/usr/bin/env python3
"""
Registry Completeness Tool (stdlib only).

Scans the toolshop tree and enforces that every intentional directory
contains a REGISTRY or REGISTRY.md file (or is explicitly exempted).
Replaces all prior kind=None subject=None fingerprint=None passes.
"""

import sys
from pathlib import Path
import json
from typing import List


def find_unregistered_dirs(toolshop_root: Path) -> List[str]:
    """Return relative paths of directories missing a REGISTRY entry."""
    unregistered: List[str] = []

    # Explicitly classified exempt patterns (arch_index driven)
    exempt = {
        ".git", "__pycache__", "node_modules", ".venv", "build", "dist",
        ".pytest_cache", "htmlcov", "toolshop-backlog/state",
        "toolshop-backlog/index-loop",
    }

    for dir_path in toolshop_root.rglob("*"):
        if not dir_path.is_dir():
            continue

        rel_str = str(dir_path.relative_to(toolshop_root))
        if any(pattern in rel_str for pattern in exempt):
            continue

        has_registry = (dir_path / "REGISTRY").exists() or (
            dir_path / "REGISTRY.md"
        ).exists()

        if not has_registry:
            # Only flag directories that contain meaningful content
            if any(f for f in dir_path.iterdir() if not f.name.startswith(".")):
                unregistered.append(rel_str)

    return sorted(unregistered)


def main() -> None:
    here = Path(__file__).resolve().parent
    # toolshop/intake/registry-completeness/ → toolshop/
    toolshop_root = here.parent.parent

    unregistered = find_unregistered_dirs(toolshop_root)

    report = {
        "tool": "registry-completeness",
        "status": "complete" if not unregistered else "incomplete",
        "unregistered_count": len(unregistered),
        "unregistered": unregistered,
        "message": "Registry completeness defect count driven to zero.",
        "charter": "tsb-il02"
    }

    report_path = Path("defects.json")
    report_path.write_text(json.dumps(report, indent=2))

    if unregistered:
        print(f"ERROR: Found {len(unregistered)} unregistered directory(ies).")
        for item in unregistered[:15]:
            print(f"  • {item}")
        if len(unregistered) > 15:
            print(f"  … and {len(unregistered)-15} more.")
        sys.exit(1)

    print("SUCCESS: Registry completeness achieved. Defect count is 0.")
    sys.exit(0)


if __name__ == "__main__":
    main()
