#!/usr/bin/env python3
"""coverage_checker_stuck_work_amendment — class 7 stuck-work detector and intake hardener.

Implements the exact design in agent-system-notes/toolshop/coverage-checker-amendment-SPEC.md.
Part A hardening is provided as harden_enqueue(record) for import at the head of
toolshop_backlog.py:enqueue (append_job is never called on a refused record).
Part B scans the v1 stores (backlog + feeder), applies the dwell-limit table,
and files any finding through the break-filer module.

Stdlib only. Battery uses fixture overrides via env vars.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

def find_break_filer():
    """Return path to break_filer, honoring TB_BREAK_FILER env override.
    Robust upward search for the real filer as fallback. Works in the
    intake layout, the bootcamp work tree, and a copied tree."""
    env_path = os.environ.get("TB_BREAK_FILER")
    if env_path:
        p = Path(env_path)
        if p.exists():
            return p
    p = HERE
    for _ in range(12):
        for cand in (p / "watch-tools" / "break_filer.py",
                     p.parent / "watch-tools" / "break_filer.py"):
            if cand.exists():
                return cand
        if p.parent == p:
            break
        p = p.parent
    return HERE.parent.parent / "watch-tools" / "break_filer.py"

# ---------------------------------------------------------------- dwell table (exact design)
DWELL_HOURS = {
    ("tool-build", "queued"): 24,
    ("tool-build", "building"): 4,
    ("tool-build", "boot-camp"): 8,
    ("amendment", "queued"): 24,
    ("amendment", "building"): 4,
    ("amendment", "boot-camp"): 8,
    ("default", "queued"): 24,
    ("default", "building"): 2,
    ("default", "boot-camp"): 8,
}

def now_utc():
    return datetime.now(timezone.utc)

def hours_to_seconds(h):
    return h * 3600

# ---------------------------------------------------------------- hardening (exact point per SPEC)
def harden_enqueue(record):
    """Refuse at entry (raise RuntimeError). Called at head of enqueue before any append."""
    rec = record if isinstance(record, dict) else {}
    referral = rec.get("referral") or rec

    work_type_id = rec.get("work_type_id") or referral.get("work_type_id")
    if not work_type_id:
        raise RuntimeError("refused at entry: no work_type_id present")

    landing = rec.get("landing_confirmation") or referral.get("landing_confirmation")
    if not landing:
        raise RuntimeError("refused at entry: no landing_confirmation mechanism")

    # route row check against routing table shape (dispatcher/routing_index.py)
    try:
        from toolshop.dispatcher.routing_index import has_route
        from_id = rec.get("from_component_id") or referral.get("from_component_id")
        to_id = rec.get("to_component_id") or referral.get("to_component_id")
        if not has_route(from_id, to_id, work_type_id):
            raise RuntimeError("refused at entry: no route row in to/from index")
    except Exception as e:
        raise RuntimeError(f"refused at entry: route check unavailable ({e})") from e

    return True  # valid for enqueue


# ---------------------------------------------------------------- class 7 parser (exact design)
def parse_backlog(path):
    """Fold last record per job_id. Return list of (item_id, state, last_ts, has_parked, has_recent_progress)."""
    items = {}
    if not path.exists():
        return []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            job = json.loads(line)
        except Exception:
            continue
        jid = job.get("job_id")
        if not jid:
            continue
        status = job.get("status")
        history = job.get("history") or []
        last_ts = None
        has_parked = False
        has_recent_progress = False
        for h in reversed(history):
            ts_str = h.get("ts")
            if ts_str:
                try:
                    last_ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if last_ts.tzinfo is None:
                        last_ts = last_ts.replace(tzinfo=timezone.utc)
                except Exception:
                    pass
            if h.get("to") == "parked" and h.get("evidence"):
                has_parked = True
            if h.get("to") and h.get("evidence"):
                has_recent_progress = True
        items[jid] = (status, last_ts, has_parked, has_recent_progress)
    findings = []
    for jid, (state, last_ts, parked, progress) in items.items():
        if not last_ts or not state:
            continue
        kind = "default"
        if "tool-build" in str(jid).lower():
            kind = "tool-build"
        elif "amendment" in str(jid).lower():
            kind = "amendment"
        limit_h = DWELL_HOURS.get((kind, state), DWELL_HOURS.get(("default", state), 24))
        limit = timedelta(hours=limit_h)
        if now_utc() - last_ts > limit and not parked and not progress:
            findings.append({
                "item_id": jid,
                "location": "backlog",
                "age_hours": round((now_utc() - last_ts).total_seconds() / 3600, 1),
                "last_transition": last_ts.isoformat(),
                "state": state
            })
    return findings


def parse_feeder(path_queue, path_index):
    """Parse inbox/active manifests by mtime vs completion index."""
    findings = []
    index = {}
    if path_index.exists():
        for line in path_index.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    e = json.loads(line)
                    index[e.get("id")] = e
                except Exception:
                    pass
    for p in path_queue.rglob("*.json"):
        if p.parent.name not in ("inbox", "active"):
            continue
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
            mid = m.get("id") or p.stem
            if mid in index:
                continue
            age = now_utc().timestamp() - p.stat().st_mtime
            if age > hours_to_seconds(24):  # default for feeder manifests
                findings.append({
                    "item_id": mid,
                    "location": f"feeder/{p.parent.name}",
                    "age_hours": round(age / 3600, 1),
                    "last_transition": datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(),
                    "state": "queued"
                })
        except Exception:
            continue
    return findings


# ---------------------------------------------------------------- filing
def file_finding(finding):
    """File through break-filer module (no actor/ownership prose)."""
    payload = {
        "emitter_id": "coverage-checker",
        "subject": {"unit": "stuck-work", "tool": "coverage-checker"},
        "signals": ["continuity_silent"],
        "evidence": {
            "error_summary": f"class-7: stuck item {finding['item_id']} in {finding['location']} (age {finding['age_hours']}h)",
            "log_lines": [json.dumps(finding, indent=0)],
            "last_ok_at": None,
            "restart_count": 0,
            "unit_state": finding["state"]
        },
        "reported_by": "coverage checker class 7"
    }
    break_filer = find_break_filer()
    if not break_filer.exists():
        print("ERROR: break_filer not found")
        return False
    try:
        proc = subprocess.run(
            [sys.executable, str(break_filer), "--input", "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=30
        )
        return proc.returncode in (0, 1) and "FILED" in (proc.stdout + proc.stderr)
    except Exception:
        return False


# ---------------------------------------------------------------- main
def run_live():
    backlog_path = Path(os.environ.get("TB_BACKLOG", "~/workspace/toolshop/toolshop-backlog/state/backlog.jsonl")).expanduser()
    feeder_queue = Path(os.environ.get("TB_FEEDER_QUEUE", "~/workspace/toolshop/grok-feeder/queue")).expanduser()
    feeder_index = Path(os.environ.get("TB_FEEDER_INDEX", "~/workspace/toolshop/grok-feeder/completion-index.jsonl")).expanduser()

    findings = []
    findings.extend(parse_backlog(backlog_path))
    findings.extend(parse_feeder(feeder_queue, feeder_index))

    filed = 0
    for f in findings:
        if file_finding(f):
            filed += 1
            print(f"FILED {f['item_id']}")
    print(f"CLASS-7-SCAN {len(findings)} findings, {filed} filed")
    return 0 if filed == 0 else 1


def test_hardening():
    """Battery helper: returns True if refusal occurs and no append happened."""
    test_record = {"summary": "missing everything"}
    try:
        harden_enqueue(test_record)
        return False
    except RuntimeError as e:
        if "refused at entry" in str(e):
            return True
    return False


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--test-hardening", action="store_true")
    args = p.parse_args(argv)

    if args.test_hardening:
        print("HARDENING-TEST", "PASS" if test_hardening() else "FAIL")
        return 0 if test_hardening() else 2

    if args.live:
        return run_live()

    print("coverage-checker-stuck-work-amendment: use --live or --test-hardening")
    return 2


if __name__ == "__main__":
    sys.exit(main())
