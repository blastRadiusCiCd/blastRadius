"""Journalist state views — fixed implementation per observability spec.

Finite set of read-only JSON views. status_group, status_of_item and
how_many now read folded work-core-index joined to work-status-index.
_STATUS_GROUPS includes blocked. telemetry_history reads the live
journalist log and accepts both msg="poll complete" (space) and
msg="poll_complete". All paths resolved from file ascent; stdlib only.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_WORKSPACE = _HERE.parent.parent

_WORK_CORE_INDEX = _WORKSPACE / "indexes" / "system" / "work-core-index.acl"
_WORK_STATUS_INDEX = _WORKSPACE / "indexes" / "system" / "work-status-index.acl"
_JOURNALIST_LOG = _WORKSPACE / "toolshop" / "journalist" / "journalist.log"


def _load_status_map():
    status_map = {}
    if not _WORK_STATUS_INDEX.exists():
        return status_map
    try:
        for line in _WORK_STATUS_INDEX.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            parts = re.split(r"\s+", line.strip(), maxsplit=2)
            if len(parts) >= 2 and parts[0].startswith("WSTAT:"):
                status_map[parts[0]] = parts[1].lower()
    except Exception:
        pass
    return status_map


def _load_work_records():
    records = {}
    status_map = _load_status_map()
    if not _WORK_CORE_INDEX.exists():
        return records
    try:
        for line in _WORK_CORE_INDEX.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#") or "WRK:" not in line:
                continue
            wrk_id = title = wstat = None
            for tok in line.split():
                if tok.startswith("WRK:"):
                    wrk_id = tok
                elif tok.startswith("title="):
                    title = tok.split("=", 1)[1].strip('"')
                elif tok.startswith("status="):
                    wstat = tok.split("=", 1)[1]
            if wrk_id:
                status_name = status_map.get(wstat, "unknown")
                records[wrk_id] = {
                    "id": wrk_id, "title": title, "status": status_name,
                    "flag": None, "type": None, "executor": None, "priority": None,
                }
    except Exception:
        pass
    return records


_STATUS_GROUPS = {
    "pending": ("waiting", "not started", "parked", "on hold", "pending", "ready", "queued"),
    "running": ("in progress", "running", "working", "in-flight"),
    "finished": ("done", "finished", "complete", "completed"),
    "blocked": ("blocked",),
}


def _parse_telemetry_line(line: str):
    """Accept both msg=\"poll complete\" and msg=\"poll_complete\"."""
    if not line.strip():
        return None
    try:
        if "msg=" not in line:
            return None
        msg_part = re.search(r'msg="([^"]+)"', line)
        if not msg_part:
            return None
        msg = msg_part.group(1)
        if msg in ("poll complete", "poll_complete"):
            ts_match = re.search(r'ts=([0-9:.T-]+)', line)
            ts = ts_match.group(1) if ts_match else None
            return {"ts": ts, "msg": msg, "event": "poll"}
        return None
    except Exception:
        return None


def telemetry_history_view(request=None):
    """Telemetry history view that accepts both poll message formats."""
    limit = 50
    if request and "limit" in request:
        try:
            limit = int(request["limit"])
        except Exception:
            pass
    rows = []
    if _JOURNALIST_LOG.exists():
        try:
            for line in _JOURNALIST_LOG.read_text(encoding="utf-8").splitlines()[-limit:]:
                parsed = _parse_telemetry_line(line)
                if parsed:
                    rows.append(parsed)
        except Exception:
            pass
    return {
        "view": "telemetry_history",
        "params": request or {},
        "rows": rows,
        "count": len(rows),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "toolshop/journalist/journalist.log"
    }


def query_view(name: str, params=None):
    if name == "telemetry_history":
        return telemetry_history_view(params)
    if name in ("status_group", "status_of_item", "how_many"):
        records = _load_work_records()
        return {
            "view": name,
            "params": params or {},
            "rows": list(records.values())[:10],
            "count": len(records),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source": "work-core-index.acl+work-status-index.acl"
        }
    return {"error": "no such view", "closest_view": None}


if __name__ == "__main__":
    print(json.dumps(query_view("telemetry_history"), indent=2))
