#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

CAP = 3
TOOL_NAME = "grok-fix-cumulative-successor-cap"

def find_backlog():
    """Ascend from __file__ looking for production backlog.jsonl."""
    current = Path(__file__).resolve().parent
    for _ in range(20):
        for candidate in (
            current / "toolshop-backlog" / "state" / "backlog.jsonl",
            current / "state" / "backlog.jsonl",
        ):
            if candidate.is_file():
                return candidate
        parent = current.parent
        if parent == current:
            break
        current = parent
    return None

def normalize_root(jid):
    """Strip trailing r<digits> (once) or -<1-2 digits> (once). Never loop.
    Timestamps and 3+ digit runs are left intact. At most one strip total."""
    if not isinstance(jid, str) or not jid:
        return str(jid)
    # (1) generation suffix r<digits> takes precedence and is stripped once
    m = re.search(r'r\d+$', jid)
    if m:
        return jid[:m.start()]
    # (2) else short disambiguator -<1 or 2 digits> stripped once
    m = re.search(r'-(\d{1,2})$', jid)
    if m:
        return jid[:m.start()]
    # (3) 3+ digit runs and plain ids stay intact
    return jid

def get_root(job):
    """Extract root for family grouping, preferring explicit fields."""
    if not isinstance(job, dict):
        return normalize_root(str(job))
    referral = job.get("referral") or job
    if isinstance(referral, dict):
        for key in ("root_job_id", "rework_of", "predecessor_job_id", "parent_job_id"):
            root_candidate = referral.get(key)
            if root_candidate:
                return normalize_root(str(root_candidate))
            inner = referral.get("referral") or {}
            if isinstance(inner, dict):
                root_candidate = inner.get(key)
                if root_candidate:
                    return normalize_root(str(root_candidate))
    jid = job.get("job_id") or job.get("referral_id", "")
    return normalize_root(jid)

def load_records(path=None):
    """Load with last-wins folding for .jsonl; support .json shapes."""
    if path is None:
        backlog = find_backlog()
        if not backlog:
            return []
        path = backlog
    else:
        path = Path(path)
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        jobs = {}
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
                if d.get("job_id"):
                    jobs[d["job_id"]] = d
            except Exception:
                continue
        return list(jobs.values())
    elif path.suffix == ".json":
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "jobs" in data:
                return data["jobs"]
            return []
        except Exception:
            return []
    return []

def group_families(records):
    """Group by normalized root; produce report entries."""
    family_map = {}
    for rec in records:
        root = get_root(rec)
        jid = rec.get("job_id", "")
        if root and jid:
            family_map.setdefault(root, set()).add(jid)
    families = []
    for root in sorted(family_map.keys()):
        job_ids = sorted(family_map[root])
        attempts = len(job_ids)
        families.append({
            "root": root,
            "attempts": attempts,
            "job_ids": job_ids,
            "capped": attempts >= CAP,
            "allowed_successors": max(0, CAP - attempts),
            "excess": max(0, attempts - CAP)
        })
    return families

def main():
    input_path = sys.argv[1] if len(sys.argv) > 1 else None
    records = load_records(input_path)
    families = group_families(records)
    report = {
        "tool": TOOL_NAME,
        "cap": CAP,
        "families": families
    }
    out_path = Path(__file__).parent / "cap-report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for fam in families:
        if fam["capped"]:
            print(f"CAPPED {fam['root']} attempts={fam['attempts']}")
    return 0

def would_allow(records, candidate_job_id):
    """Pure function: False only if family already at CAP and candidate is new."""
    if not records or not candidate_job_id:
        return True
    root = get_root({"job_id": candidate_job_id})
    family_ids = {
        rec.get("job_id", "") for rec in records
        if get_root(rec) == root
    }
    if candidate_job_id in family_ids:
        return True
    return len(family_ids) < CAP

if __name__ == "__main__":
    sys.exit(main())
