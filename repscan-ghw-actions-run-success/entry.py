#!/usr/bin/env python3
"""Deterministic handler for ghw-actions-run-success events.

Replaces repeated manual ledger passes. stdlib only.
"""
import sys
import json
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload", required=True, help="Path to JSON payload")
    args = parser.parse_args()

    payload_path = Path(args.payload)
    if not payload_path.exists():
        print(f"Error: payload file not found: {payload_path}", file=sys.stderr)
        sys.exit(1)

    with open(payload_path) as f:
        payload = json.load(f)

    # Navigate common GitHub workflow_run success shape
    workflow_run = payload.get("workflow_run") or payload.get("check_run") or {}
    repo = (
        payload.get("repository", {}).get("full_name")
        or workflow_run.get("repository", {}).get("full_name")
        or "unknown/repo"
    )
    workflow_name = workflow_run.get("name") or workflow_run.get("title") or "unknown-workflow"
    conclusion = workflow_run.get("conclusion") or workflow_run.get("status") or "unknown"
    run_id = workflow_run.get("id") or workflow_run.get("run_id")

    if conclusion.lower() not in ("success", "completed"):
        print(f"Error: run conclusion was '{conclusion}', expected success", file=sys.stderr)
        sys.exit(2)

    summary = f"GitHub Actions run succeeded: {workflow_name} on {repo} (run_id={run_id})"

    metadata = {
        "tool": "repscan-ghw-actions-run-success",
        "repository": repo,
        "workflow": workflow_name,
        "conclusion": conclusion,
        "run_id": run_id,
        "status": "success",
        "replaces": "d73e33a5c088f899"
    }

    print(summary)

    Path("output-summary.txt").write_text(summary)
    Path("output-metadata.json").write_text(json.dumps(metadata, indent=2))

    print("repscan-ghw-actions-run-success: completed deterministically")


if __name__ == "__main__":
    main()
