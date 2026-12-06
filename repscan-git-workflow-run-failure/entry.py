#!/usr/bin/env python3
"""Deterministic analyzer for GitHub Actions workflow run failures.

Replaces the repeated manual triage pattern identified by the repetition scanner.
Uses only stdlib as required.
"""

import sys
import json
from pathlib import Path
from typing import Any


def load_event() -> dict[str, Any]:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    # Normalize: accept either full event or direct workflow_run object
    return data.get("workflow_run", data)


def categorize(run: dict[str, Any]) -> str:
    """Simple but deterministic categorization based on available fields."""
    conclusion = run.get("conclusion", "").lower()
    if conclusion != "failure":
        return "not_a_failure"

    name = (run.get("name") or "").lower()
    title = (run.get("display_title") or "").lower()
    head = (run.get("head_branch") or "").lower()
    logs = str(run.get("logs") or run.get("error_message") or "").lower()

    text = f"{name} {title} {head} {logs}"

    if any(k in text for k in ("timeout", "timed out", "exceeded", "deadline")):
        return "timeout"
    if any(k in text for k in ("permission", "forbidden", "unauthorized", "403", "401")):
        return "permission_error"
    if any(k in text for k in ("test", "pytest", "jest", "assert", "failures=", "0 failed")):
        return "test_failure"
    if any(k in text for k in ("build", "compile", "syntax", "error:", "failed to build")):
        return "build_failure"
    if any(k in text for k in ("network", "connection", "dns", "unreachable", "rate limit")):
        return "infrastructure_network"
    if any(k in text for k in ("cache", "restore", "upload", "download")):
        return "cache_failure"

    return "other"


def generate_recommendation(category: str, run: dict[str, Any]) -> str:
    recs = {
        "timeout": "Increase job timeout or optimize slowest steps. Check for resource contention or external service latency.",
        "test_failure": "Examine the failing test output. Review recent changes to the affected modules.",
        "build_failure": "Check compiler or dependency errors in the workflow logs. Verify matrix or environment setup.",
        "permission_error": "Update GITHUB_TOKEN permissions or required secrets. Verify OIDC configuration if used.",
        "infrastructure_network": "Retry the workflow. If persistent, investigate GitHub status or self-hosted runner network.",
        "cache_failure": "Invalidate the cache or update cache keys. Check restore/upload steps for path or key collisions.",
        "other": "Inspect the raw workflow logs. Consider adding more diagnostic output or using workflow_dispatch for debugging.",
    }
    return recs.get(category, recs["other"])


def main() -> None:
    run = load_event()

    category = categorize(run)

    report = {
        "tool": "repscan-git-workflow-run-failure",
        "run_id": run.get("id"),
        "workflow_name": run.get("name") or run.get("workflow_name"),
        "repository": run.get("repository", {}).get("full_name") if isinstance(run.get("repository"), dict) else run.get("repository"),
        "head_branch": run.get("head_branch"),
        "head_sha": run.get("head_sha"),
        "conclusion": run.get("conclusion"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "category": category,
        "recommendation": generate_recommendation(category, run),
        "raw_event_fingerprint": "5534f99518e65652"
    }

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
