#!/usr/bin/env python3
"""Core implementation for repscan-git-batteries-workflow-run.

Processes GitHub workflow_run events for the git-batteries repository,
producing a deterministic normalized record. Uses only Python standard
library as required by the charter.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def load_payload(source: str | None = None) -> dict[str, Any]:
    """Load payload from file, stdin, or argument."""
    if source and Path(source).is_file():
        with open(source) as f:
            data = json.load(f)
    elif not sys.stdin.isatty():
        data = json.load(sys.stdin)
    else:
        # Example payload for direct execution during testing
        data = {
            "workflow_run": {
                "id": 46320204827,
                "name": "CI",
                "head_branch": "main",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2026-12-05T10:23:15Z",
                "updated_at": "2026-12-05T10:28:42Z",
                "run_number": 1842,
                "event": "push"
            }
        }
    return data.get("workflow_run", data)


def normalize(run: dict[str, Any]) -> dict[str, Any]:
    """Return deterministic normalized representation."""
    conclusion = run.get("conclusion")
    if conclusion == "success":
        outcome = "green"
    elif conclusion in ("failure", "timed_out", "cancelled"):
        outcome = "red"
    else:
        outcome = "yellow"

    return {
        "tool": "repscan-git-batteries-workflow-run",
        "fingerprint": "6cc291a473359469",
        "repository": "git-batteries",
        "run_id": run.get("id"),
        "workflow_name": run.get("name"),
        "head_branch": run.get("head_branch"),
        "status": run.get("status"),
        "conclusion": conclusion,
        "outcome": outcome,
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "run_number": run.get("run_number"),
        "event": run.get("event"),
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "normalized": True
    }


def main() -> None:
    payload = load_payload(sys.argv[1] if len(sys.argv) > 1 else None)
    result = normalize(payload)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
