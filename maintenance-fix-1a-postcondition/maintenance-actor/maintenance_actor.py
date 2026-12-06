import json
import os

def _backlog_has_job(store_path, job_id):
    """Last-wins read-back: the job is in the store with a non-failure status."""
    if not job_id or not os.path.exists(store_path):
        return False
    found = None
    with open(store_path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("job_id") == job_id:
                found = d
    if not found:
        return False
    status = found.get("status", "")
    if status in ("parked", "failed", "error", "aborted", "rejected"):
        return False
    return True
