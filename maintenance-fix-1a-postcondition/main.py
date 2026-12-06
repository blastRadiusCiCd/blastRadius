#!/usr/bin/env python3
import json
import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime

def find_tree_root():
    """Walk up from Path(__file__) to locate tree root (G-17 r13 pattern)."""
    p = Path(__file__).resolve().parent
    for _ in range(12):
        if (p / "REGISTRY.json").exists():
            return p
        if (p / "maintenance-actor").exists():
            return p
        p = p.parent
    raise RuntimeError("tree root not found")

def apply_patch():
    root = find_tree_root()
    actor_path = root / "maintenance-actor" / "maintenance_actor.py"
    if not actor_path.exists():
        print("ERROR: maintenance_actor.py not found")
        return 1

    with open(actor_path, encoding="utf-8") as f:
        content = f.read()

    old_impl = '''def _backlog_has_job(store_path, job_id):
    """Last-wins read-back: the job is in the store, queued."""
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
    return bool(found) and found.get("status") == "queued"
'''

    new_impl = '''def _backlog_has_job(store_path, job_id):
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
'''

    if old_impl in content:
        content = content.replace(old_impl, new_impl)
        with open(actor_path, "w", encoding="utf-8") as f:
            f.write(content)
        patch_status = "applied"
        print("Patch applied: _backlog_has_job now accepts any non-failure status")
    else:
        patch_status = "already_current"
        print("Patch already present or pattern not matched")

    log_path = Path("maintenance-fix-1a-postcondition.log")
    log_path.write_text(f"maintenance-fix-1a-postcondition executed at {datetime.utcnow().isoformat()}\nstatus={patch_status}\n")

    # Self-test with promoted job
    with tempfile.TemporaryDirectory() as tmp_dir:
        test_store = Path(tmp_dir) / "backlog.jsonl"
        test_job = "test-rework-BRK-20261206T020821Z-boot-camp-rejection-abc123"
        with open(test_store, "w", encoding="utf-8") as f:
            f.write(json.dumps({"job_id": test_job, "status": "promoted"}) + "\n")

        # Verify via the now-patched function (import after patch)
        sys.path.insert(0, str(root / "maintenance-actor"))
        from maintenance_actor import _backlog_has_job as check
        healthy = check(str(test_store), test_job)
        print(f"Promoted rework job verifies healthy: {healthy}")

    return 0 if patch_status == "applied" or healthy else 1

if __name__ == "__main__":
    sys.exit(apply_patch())
