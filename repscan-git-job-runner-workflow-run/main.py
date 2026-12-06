import sys
import json
from datetime import datetime


def normalize_workflow_run(payload):
    """Normalize a GitHub workflow_run payload into a canonical activity record.

    Accepts either a full webhook payload (with top-level 'workflow_run' key)
    or a bare workflow_run object.
    """
    if isinstance(payload, dict) and "workflow_run" in payload:
        run = payload["workflow_run"]
    else:
        run = payload or {}

    record = {
        "kind": "git-activity",
        "subject": "job-runner-workflow-run",
        "fingerprint": "9cf6e7905810213c",
        "repo_full_name": (
            run.get("repository", {}).get("full_name")
            if isinstance(run.get("repository"), dict)
            else run.get("repo_full_name")
        ),
        "workflow_name": run.get("name") or run.get("workflow_name"),
        "run_id": run.get("id"),
        "run_attempt": run.get("run_attempt", 1),
        "status": run.get("status"),
        "conclusion": run.get("conclusion"),
        "actor_login": (
            run.get("actor", {}).get("login")
            if isinstance(run.get("actor"), dict)
            else run.get("actor_login")
        ),
        "head_branch": run.get("head_branch"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
        "run_started_at": run.get("run_started_at"),
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "replaces": "manual-pass-for-fingerprint-9cf6e7905810213c",
    }

    # Remove keys with None values for cleanliness
    record = {k: v for k, v in record.items() if v is not None}
    return record


def main():
    input_text = sys.stdin.read().strip()
    if not input_text:
        print(json.dumps({"error": "No input provided on stdin"}, indent=2))
        sys.exit(1)

    try:
        payload = json.loads(input_text)
        record = normalize_workflow_run(payload)
        print(json.dumps(record, indent=2))
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON: {str(e)}"}, indent=2))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({"error": f"Processing failed: {str(e)}"}, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
