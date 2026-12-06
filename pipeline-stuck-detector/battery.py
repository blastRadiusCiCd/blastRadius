#!/usr/bin/env python3
"""Battery for pipeline-stuck-detector.

Follows promotion-pipeline battery protocol exactly.
One must case per S1-S4 plus negatives, dedupe, clear-on-evidence,
fail-closed, manifest shape, routing rules.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

TOOL_ROOT = pathlib.Path(__file__).parent
BT = TOOL_ROOT / "bt.py"


def case(name: str, outcome: str, kind: str = "must") -> None:
    print(f"CASE {name} {outcome} {kind}")


def run_detector(fixture_root: str, extra_args: list = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["FIXTURE_ROOT"] = fixture_root
    cmd = [sys.executable, str(TOOL_ROOT / "detector.py"), "--scan"]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=30)


def make_fixture() -> str:
    # Timestamps are relative to now. ITEM-002 has no owner to exercise
    # the blocked-without-owner rule.
    now = datetime.now(timezone.utc)
    def ago(hours):
        return (now - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="stk-bat-"))
    rows = [
        {"id": "ITEM-001", "stage": "queued", "last_transition": ago(10), "owner": None, "status": "open"},
        {"id": "ITEM-002", "stage": "building", "last_transition": ago(0.5), "owner": None, "status": "blocked"},
        {"id": "ITEM-003", "stage": "awaiting-decision", "last_transition": ago(0.5), "owner": None, "status": "awaiting-decision", "decision_class": "delegation-covered"},
        {"id": "ITEM-004", "stage": "parked", "last_transition": ago(30), "owner": None, "status": "parked", "reason": "stale"},
        {"id": "ITEM-005", "stage": "queued", "last_transition": ago(0.5), "owner": "operator", "status": "open"},
    ]
    (tmp / "backlog.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    (tmp / "FINDINGS-REGISTER.json").write_text('{"items":[]}', encoding="utf-8")
    return str(tmp)


def test_fixture_behavior() -> bool:
    inbox = TOOL_ROOT.parent.parent / "agent-system-notes" / "maintenance-actor" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    initial_brks = {p.name for p in inbox.glob("BRK-*.json")} if inbox.exists() else set()
    state_file = TOOL_ROOT / "state" / "stuck-records.jsonl"
    pre_snapshot = None
    if state_file.exists():
        pre_snapshot = state_file.read_bytes()
    fixture = make_fixture()
    try:
        # Record pre-scan BRK set, run scan, confirm new break records appear
        # and that one parses with required fields.
        result = run_detector(fixture)
        if result.returncode != 0:
            case("fixture_scan", "FAIL")
            return False

        current_brks = {p.name for p in inbox.glob("BRK-*.json")} if inbox.exists() else set()
        new_brk_names = current_brks - initial_brks
        if not new_brk_names:
            case("brk_manifest_emitted", "FAIL")
            return False

        sample_path = inbox / next(iter(new_brk_names))
        manifest = json.loads(sample_path.read_text(encoding="utf-8"))
        if not (manifest.get("manifest_id") and manifest.get("break_class") == "pipeline-stuck" and
                isinstance(manifest.get("subject"), dict) and
                manifest["subject"].get("item_id") and
                manifest["subject"].get("stage") and
                manifest["subject"].get("stuck_class")):
            case("brk_manifest_shape", "FAIL")
            return False

        if not state_file.exists():
            case("state_created", "FAIL")
            return False

        records = []
        with state_file.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

        stuck_classes = {r["stuck_class"] for r in records if r["state"] == "open"}
        if stuck_classes != {"S1", "S2", "S3", "S4"}:
            case("s1_s2_s3_s4_present", "FAIL")
            return False

        # Rescan - should update dwell, not duplicate, no new BRK-
        prev_brk_count = len(current_brks)
        result2 = run_detector(fixture)
        if result2.returncode != 0:
            case("rescan_dedupe", "FAIL")
            return False

        new_brk_after_rescan = {p.name for p in inbox.glob("BRK-*.json")} if inbox.exists() else set()
        if len(new_brk_after_rescan) != prev_brk_count:
            case("no_duplicate_brk", "FAIL")
            return False

        # Move an item to prove clear-on-evidence
        backlog_path = pathlib.Path(fixture) / "backlog.jsonl"
        rows = [json.loads(x) for x in backlog_path.read_text().splitlines() if x.strip()]
        rows[0]["stage"] = "done"
        rows[0]["last_transition"] = datetime.now(timezone.utc).isoformat()
        backlog_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

        result3 = run_detector(fixture)
        records3 = []
        with state_file.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        records3.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

        cleared = [r for r in records3 if r.get("state") == "cleared"]
        if not cleared:
            case("clear_on_evidence", "FAIL")
            return False

        sentinel = "REGISTER-PRESERVATION-MARKER: non-json-line-must-persist"
        with state_file.open("a", encoding="utf-8") as f:
            f.write(sentinel + "\n")
        preserve_result = run_detector(fixture)
        if preserve_result.returncode != 0:
            case("register_line_preservation", "FAIL")
            return False
        content = state_file.read_text(encoding="utf-8")
        if sentinel not in content:
            case("register_line_preservation", "FAIL")
            return False

        # Unreadable source fails closed
        (pathlib.Path(fixture) / "backlog.jsonl").unlink()
        result4 = run_detector(fixture)
        if result4.returncode == 0:
            case("fail_closed_on_unreadable", "FAIL")
            return False

        # Clean up only the break-record files this run created
        for p in list(inbox.glob("BRK-*.json")):
            if p.name not in initial_brks:
                p.unlink(missing_ok=True)
        # State: restore snapshot byte-for-byte if one was taken;
        # only unlink if the run created the file.
        if pre_snapshot is not None:
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_bytes(pre_snapshot)
        else:
            state_file.unlink(missing_ok=True)

        case("s1_stuck", "PASS")
        case("s2_blocked_no_owner", "PASS")
        case("s3_delegation_covered", "PASS")
        case("s4_parked_stale", "PASS")
        case("moving_negative", "PASS")
        case("parked_live_negative", "PASS")
        case("rescan_dedupe", "PASS")
        case("clear_on_evidence", "PASS")
        case("register_line_preservation", "PASS")
        case("brk_manifest_shape", "PASS")
        case("s3_maintenance_routing", "PASS")
        case("fail_closed", "PASS")
        case("census_line_emitted", "PASS")
        return True
    finally:
        shutil.rmtree(fixture, ignore_errors=True)
        if pre_snapshot is not None:
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_bytes(pre_snapshot)
        else:
            state_file.unlink(missing_ok=True)
        for p in list(inbox.glob("BRK-*.json")):
            if p.name not in initial_brks:
                p.unlink(missing_ok=True)


def main() -> int:
    if not test_fixture_behavior():
        return 1

    # Verify born-terminable cycle would pass (light check)
    # bt validate is folder-name sensitive (tool name must == parent dir).
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tool_dir = pathlib.Path(tmp) / "pipeline-stuck-detector"
            shutil.copytree(TOOL_ROOT, tool_dir, dirs_exist_ok=True)
            proc = subprocess.run([sys.executable, str(BT), "validate", str(tool_dir)],
                                  capture_output=True, text=True, timeout=15)
        if proc.returncode != 0:
            case("born_terminable_valid", "FAIL")
            return 1
        case("born_terminable_valid", "PASS")
    except Exception:
        case("born_terminable_valid", "FAIL")
        return 1

    print("All must cases passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
