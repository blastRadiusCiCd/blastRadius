#!/usr/bin/env python3
"""
Deterministic intake tool for git-workflow-run-success events.
Stdlib only. Normalizes GitHub workflow_run success payloads into
a canonical shape for the repetition scanner pipeline.
"""

import sys
import json
from typing import Any, Dict


def normalize(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Return a stable, flat representation of a successful workflow run."""
    # Support both webhook wrapper and bare workflow_run object
    if "workflow_run" in payload:
        run = payload["workflow_run"]
        repo = payload.get("repository") or run.get("repository") or run.get("head_repository", {})
    else:
        run = payload
        repo = run.get("repository") or run.get("head_repository", {})

    repo_full_name = repo.get("full_name")
    if not repo_full_name and run.get("html_url"):
        repo_full_name = run["html_url"].split("/actions/runs/", 1)[0].replace("https://github.com/", "")

    normalized = {
        "kind": "git-activity",
        "subject": "git-workflow-run-success",
        "fingerprint": f"9a008b13-{run.get('id', 'unknown')}",
        "repo": repo_full_name,
        "workflow_id": run.get("workflow_id"),
        "workflow_name": run.get("name") or run.get("workflow_name"),
        "run_id": run.get("id"),
        "run_attempt": run.get("run_attempt", 1),
        "run_number": run.get("run_number"),
        "conclusion": run.get("conclusion", "success"),
        "status": run.get("status", "completed"),
        "head_branch": run.get("head_branch"),
        "head_sha": run.get("head_sha"),
        "actor_login": (run.get("actor") or {}).get("login"),
        "triggering_actor_login": (run.get("triggering_actor") or {}).get("login"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "html_url": run.get("html_url"),
        "event": payload.get("action", "completed"),
        "tool": "repscan-git-workflow-run-success",
    }
    return {k: v for k, v in normalized.items() if v is not None}


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] not in ("-", "--stdin"):
        with open(sys.argv[1], encoding="utf-8") as f:
            payload = json.load(f)
    else:
        payload = json.load(sys.stdin)

    result = normalize(payload)
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
