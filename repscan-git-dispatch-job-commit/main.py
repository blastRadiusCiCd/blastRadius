#!/usr/bin/env python3
"""Entry point for repscan-git-dispatch-job-commit.

Normalizes raw git-dispatch-job-commit events into the canonical
repetition-scanner intake format. Stdlib only.
"""
import argparse
import json
import sys
from pathlib import Path


def normalize(event: dict) -> dict:
    # Extract commit information from multiple possible locations
    commit = event.get("commit") or {}
    workflow_run = event.get("workflow_run") or {}
    head_commit = workflow_run.get("head_commit") or {}
    repository = event.get("repository") or {}
    sender = event.get("sender") or event.get("actor") or {}

    return {
        "kind": "git-activity",
        "subject": "git-dispatch-job-commit",
        "fingerprint": "021ca2d7c7c749a9",
        "occurred_at": event.get("timestamp") or event.get("created_at") or "unknown",
        "repo": repository.get("full_name") or "unknown/repo",
        "commit_sha": (
            commit.get("sha")
            or head_commit.get("id")
            or workflow_run.get("head_sha")
            or "unknown"
        ),
        "commit_message": (
            commit.get("message")
            or head_commit.get("message")
            or "No commit message"
        ).strip(),
        "actor": sender.get("login") or "unknown",
        "raw": event
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True,
                       help="Path to raw event JSON")
    parser.add_argument("--output", type=Path, required=True,
                       help="Path to write normalized record")
    args = parser.parse_args()

    try:
        with open(args.input) as f:
            event = json.load(f)
    except Exception as e:
        print(f"Failed to read input: {e}", file=sys.stderr)
        sys.exit(1)

    normalized = normalize(event)

    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w") as f:
            json.dump(normalized, f, indent=2)
    except Exception as e:
        print(f"Failed to write output: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Normalized git-dispatch-job-commit event to {args.output}")


if __name__ == "__main__":
    main()
