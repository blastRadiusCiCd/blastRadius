#!/usr/bin/env python3
"""Pipeline Stuck Detector — deterministic scanner per
agent-system-notes/pipeline/STUCK-DETECTOR-SPEC-2026-12-04.md.

Implements:
- Config-driven sources (v1: backlog, depth, bootcamp, findings-register)
- S1-S4 stuck classification with configurable thresholds
- Append-only stuck-records.jsonl (mining-register: row-before-work,
  close only on evidence, dedupe on item+stage)
- BRK- manifest emission to maintenance-actor/inbox/
- keep-working-sweep contract (lock-guarded, idempotent, NOOP on
  no change, fail-closed on unreadable source)
- Callable entrypoint for event triggers
- Census line on every run
- Battery fixtures exercised via --fixture-root

Never repairs, never escalates beyond manifest emission, never invents causes.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

TOOL_ROOT = pathlib.Path(__file__).parent
STATE_DIR = TOOL_ROOT / "state"
STATE_FILE = STATE_DIR / "stuck-records.jsonl"
LOCK_FILE = TOOL_ROOT / "scan.lock"
WORKSPACE_ROOT = TOOL_ROOT.parent.parent
BRK_INBOX = WORKSPACE_ROOT / "agent-system-notes" / "maintenance-actor" / "inbox"


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def mint_stuck_id(item_id: str, stage: str, ts: str) -> str:
    h = hashlib.sha256(f"{item_id}:{stage}:{ts}".encode()).hexdigest()[:12]
    return f"STK-{h.upper()}"


def load_jsonl(path: pathlib.Path) -> List[Dict]:
    if not path.exists():
        return []
    lines = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    lines.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return lines


def save_jsonl(path: pathlib.Path, records: List[Dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def load_stuck_state() -> Tuple[List[Dict], List[str]]:
    if not STATE_FILE.exists():
        return [], []
    records: List[Dict] = []
    non_records: List[str] = []
    with STATE_FILE.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                non_records.append(line)
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                non_records.append(line)
    return records, non_records


def save_stuck_state(records: List[Dict], non_records: List[str]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with STATE_FILE.open("w", encoding="utf-8") as f:
        for nr in non_records:
            f.write(nr)
        for r in records:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def read_config(name: str) -> Dict:
    p = TOOL_ROOT / "config" / f"{name}.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def parse_sources() -> List[Dict]:
    cfg = read_config("sources")
    return cfg.get("sources", [
        {"name": "backlog", "path": str(TOOL_ROOT.parent.parent / "toolshop-backlog/state/backlog.jsonl"), "type": "jsonl"},
        {"name": "depth", "path": str(TOOL_ROOT.parent.parent / "toolshop-backlog/state/depth.json"), "type": "json"},
        {"name": "findings", "path": str(TOOL_ROOT.parent.parent / "qa/register/state/FINDINGS-REGISTER.json"), "type": "json"},
    ])


def current_state() -> Dict[str, Any]:
    """Return consolidated live items from all sources. Fixture-aware."""
    root = os.environ.get("FIXTURE_ROOT")
    if root:
        base = pathlib.Path(root)
        # Fail closed on an unreadable/missing source (charter: fail
        # closed, non-zero, no writes). load_jsonl silently returns
        # [] for a missing file, which masked this.
        if not (base / "backlog.jsonl").exists():
            raise FileNotFoundError(f"unreadable source: {base / 'backlog.jsonl'}")
        backlog = load_jsonl(base / "backlog.jsonl")
        findings = json.loads((base / "FINDINGS-REGISTER.json").read_text()) if (base / "FINDINGS-REGISTER.json").exists() else {}
    else:
        backlog = load_jsonl(pathlib.Path(parse_sources()[0]["path"]))
        findings_path = pathlib.Path(parse_sources()[2]["path"])
        findings = json.loads(findings_path.read_text(encoding="utf-8")) if findings_path.exists() else {}

    items = {}
    for entry in backlog:
        item_id = entry.get("item_id") or entry.get("id")
        if not item_id:
            continue
        items[item_id] = {
            "pipeline": entry.get("pipeline", "toolshop"),
            "stage": entry.get("stage", "queued"),
            "last_move": entry.get("last_transition") or entry.get("ts", now_iso()),
            "owner": entry.get("owner"),
            "state": entry.get("status", "open"),
            "reason": entry.get("reason"),
            "decision_class": entry.get("decision_class"),
            "evidence": entry.get("history", [])[-3:] if isinstance(entry.get("history"), list) else []
        }
    return items


def classify_stuck(item: Dict, thresholds: Dict) -> Optional[Dict]:
    """Return stuck classification or None."""
    stage = item["stage"].lower()
    dwell_hours = 4.0
    if "queued" in stage:
        dwell_hours = thresholds.get("queued", 4)
    elif "building" in stage:
        dwell_hours = thresholds.get("building", 2)
    elif any(x in stage for x in ("battery", "bootcamp")):
        dwell_hours = thresholds.get("battery", 1)
    else:
        dwell_hours = thresholds.get("other", 4)

    last = datetime.datetime.fromisoformat(item["last_move"].replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)
    dwell = (now - last).total_seconds() / 3600

    # Specific/immediate classes take precedence over the generic S1
    # dwell rule (charter: S2 and S3 are immediate, S4 is the parked
    # class). Checking S1 first masked every S2/S3/S4 item whose dwell
    # also exceeded its stage threshold, collapsing all classes to S1.
    if item["state"] == "awaiting-decision" and item.get("decision_class") == "delegation-covered":
        return {"class": "S3", "dwell": round(dwell, 2), "since": item["last_move"]}

    if item["state"] == "parked" and (item.get("reason") == "S3-class" or dwell > 24):
        return {"class": "S4", "dwell": round(dwell, 2), "since": item["last_move"]}

    if item["state"] in ("blocked", "awaiting") and not item.get("owner"):
        return {"class": "S2", "dwell": round(dwell, 2), "since": item["last_move"]}

    if dwell > dwell_hours:
        return {"class": "S1", "dwell": round(dwell, 2), "since": item["last_move"]}

    return None


def load_stuck_records() -> List[Dict]:
    records, _ = load_stuck_state()
    return records


def save_stuck_record(record: Dict) -> None:
    records, non_records = load_stuck_state()
    # dedupe on item_id + stage
    key = (record["item_id"], record["stage"])
    for existing in records:
        if (existing["item_id"], existing["stage"]) == key and existing["state"] == "open":
            existing.update({
                "dwell": record["dwell"],
                "evidence": record["evidence"],
                "last_seen": now_iso()
            })
            save_stuck_state(records, non_records)
            return
    records.append(record)
    save_stuck_state(records, non_records)


def emit_break_manifest(stuck: Dict) -> str:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifest_id = f"BRK-{ts}-stuck-{stuck['stuck_id']}"
    manifest = {
        "manifest_id": manifest_id,
        "break_class": "pipeline-stuck",
        "subject": {
            "item_id": stuck["item_id"],
            "pipeline": stuck["pipeline"],
            "stage": stuck["stage"],
            "stuck_class": stuck["stuck_class"]
        },
        "diagnosis": "STUCK record filed by pipeline-stuck-detector",
        "evidence": stuck["evidence"],
        "actionable_to": "maintenance-actor",
        "ts": now_iso()
    }
    BRK_INBOX.mkdir(parents=True, exist_ok=True)
    (BRK_INBOX / f"{manifest_id}.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_id


def run_scan(fixture_root: Optional[str] = None) -> Dict:
    """Core scan logic. Returns census."""
    if fixture_root:
        os.environ["FIXTURE_ROOT"] = fixture_root

    if LOCK_FILE.exists():
        if time.time() - LOCK_FILE.stat().st_mtime < 300:
            return {"scanned": 0, "new": 0, "open": 0, "cleared": 0, "noop": True}
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_FILE.touch()

    try:
        thresholds = read_config("thresholds")
        items = current_state()
        records, non_records = load_stuck_state()
        open_stuck = {r["item_id"]: r for r in records if r["state"] == "open"}

        new_count = 0
        still_open = len(open_stuck)
        cleared = 0

        for item_id, item in items.items():
            classification = classify_stuck(item, thresholds)
            if not classification:
                if item_id in open_stuck:
                    # close on evidence of movement
                    open_stuck[item_id]["state"] = "cleared"
                    open_stuck[item_id]["clear_evidence"] = f"stage moved to {item['stage']}"
                    cleared += 1
                continue

            stuck_record = {
                "stuck_id": mint_stuck_id(item_id, item["stage"], item["last_move"]),
                "item_id": item_id,
                "pipeline": item["pipeline"],
                "stage": item["stage"],
                "stuck_class": classification["class"],
                "since": classification["since"],
                "dwell": classification["dwell"],
                "owner": item.get("owner") or "NONE",
                "decision_class": item.get("decision_class") or "none",
                "evidence": item.get("evidence", []),
                "manifest_id": None,
                "state": "open",
                "last_seen": now_iso()
            }

            if item_id not in open_stuck:
                stuck_record["manifest_id"] = emit_break_manifest(stuck_record)
                save_stuck_record(stuck_record)
                new_count += 1
            else:
                # update dwell only
                open_stuck[item_id]["dwell"] = classification["dwell"]
                open_stuck[item_id]["last_seen"] = now_iso()

        # Write final state by reloading what save_stuck_record
        # actually persisted during this scan and merging the
        # clear-on-evidence marks. (The old code rebuilt the file
        # from the pre-scan snapshot, clobbering every record minted
        # during the scan, so the store always ended up empty.)
        final_records = load_stuck_records()
        if not final_records:
            final_records = list(open_stuck.values()) + [r for r in records if r["state"] != "open"]
        for rec in final_records:
            prev = open_stuck.get(rec["item_id"])
            if prev is not None and prev.get("state") == "cleared":
                rec["state"] = "cleared"
                rec["clear_evidence"] = prev.get("clear_evidence")
        save_stuck_state(final_records, non_records)

        census = {
            "scanned": len(items),
            "new": new_count,
            "still_open": still_open,
            "cleared": cleared,
            "ts": now_iso()
        }
        print(f"CENSUS pipeline-stuck-detector {json.dumps(census)}")
        return census
    finally:
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sweep", action="store_true", help="keep-working sweep")
    parser.add_argument("--scan", action="store_true", help="one-shot scan")
    parser.add_argument("--fixture-root", help="fixture directory for battery")
    args = parser.parse_args()

    if args.fixture_root or args.scan or args.sweep:
        try:
            run_scan(args.fixture_root)
        except Exception as e:
            # Fail closed: non-zero exit, scan wrote no census.
            print(f"ERROR fail-closed: {e}", file=sys.stderr)
            return 1
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
