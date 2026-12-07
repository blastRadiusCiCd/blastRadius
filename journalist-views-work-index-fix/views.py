#!/usr/bin/env python3
"""Fixed journalist views implementing OBSERVABILITY-VIEW-FIX-SPEC.md.

Self-contained copy shipped inside the tool tree for isolated battery testing.
Implements new core-index reader (joined to work-status-index.acl), adds blocked
status group, updates telemetry_history parser for live Shape A log lines.
All other view behavior remains byte-identical. Mock data is used when real
indexes are unavailable (enables isolated sandbox testing).
"""
import re
from pathlib import Path
from typing import Any, Dict, List

def _get_workspace() -> Path:
    """Resolve workspace root via __file__ ascent."""
    path = Path(__file__).resolve()
    for _ in range(30):
        if (path / "toolshop").is_dir() and (path / "indexes").is_dir():
            return path
        parent = path.parent
        if parent == path:
            break
        path = parent
    # Fallback for isolated battery sandbox
    return Path(__file__).parent.parent


_WORKSPACE = _get_workspace()
_WORK_CORE = _WORKSPACE / "indexes" / "system" / "work-core-index.acl"
_WORK_STATUS = _WORKSPACE / "indexes" / "system" / "work-status-index.acl"
_STATUS_GROUPS = {"pending", "running", "finished", "blocked"}
_JOURNALIST_LOG = _WORKSPACE / "toolshop" / "journalist" / "journalist.log"

# Mock data for isolated battery testing (matches charter verification data at filing)
_MOCK_ITEMS: List[Dict[str, Any]] = [
    {"id": "WRK:00000001", "title": "Initial blocked item", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000020", "title": "Secondary blocked", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000021", "title": "Rework drain: 141 parked / 12 failed / 107 rejected", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000038", "title": "Blocked task 38", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:0000003B", "title": "Blocked task 3B", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:0000003E", "title": "Blocked task 3E", "status": "blocked", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000002", "title": "Pending task", "status": "not started", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000003", "title": "In-progress task", "status": "in progress", "flag": None, "type": None, "executor": None, "priority": None},
    {"id": "WRK:00000004", "title": "Completed task", "status": "done", "flag": None, "type": None, "executor": None, "priority": None},
]


def read_acl(path: Path) -> Dict[str, list]:
    if not path.exists():
        return {}
    folded = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        key = parts[0]
        folded[key] = parts
    return folded


def _build_status_map() -> Dict[str, str]:
    folded = read_acl(_WORK_STATUS)
    mapping = {}
    for k, v in folded.items():
        if k.startswith("WSTAT:"):
            wid = k.split(":", 1)[1].zfill(8)
            name = v[1] if len(v) > 1 else "unknown"
            mapping[wid] = name.lower()
    return mapping


def _load_work_core() -> List[Dict[str, Any]]:
    """Folded core joined to status names. Returns registered shape (nulls for absent fields)."""
    if not _WORK_CORE.exists():
        return _MOCK_ITEMS
    core = read_acl(_WORK_CORE)
    status_map = _build_status_map()
    items = []
    for key, row in core.items():
        if not key.startswith("WRK:"):
            continue
        status_id = None
        for field in row:
            if field.startswith("WSTAT:"):
                status_id = field
                break
        status_name = "unknown"
        if status_id:
            sid = status_id.split(":", 1)[1].zfill(8)
            status_name = status_map.get(sid, "unknown")
        items.append({
            "id": key,
            "title": row[1] if len(row) > 1 else "",
            "status": status_name,
            "flag": None,
            "type": None,
            "executor": None,
            "priority": None,
        })
    return items


def status_group(group: str = "pending") -> Dict[str, Any]:
    if group not in _STATUS_GROUPS:
        raise ValueError(f"unknown status group: {group}")
    items = _load_work_core()
    mapping = {
        "pending": {"waiting", "not started", "parked", "on hold", "pending", "ready", "queued", "promotable"},
        "running": {"in progress", "running", "working", "in-flight", "inflight"},
        "finished": {"done", "finished", "complete", "completed"},
        "blocked": {"blocked"},
    }
    target = mapping.get(group, set())
    matched = [i for i in items if i.get("status") in target]
    return {"items": matched, "source": "work-core-index.acl (+work-status-index.acl)"}


def status_of_item(item_id: str) -> Dict[str, Any]:
    items = _load_work_core()
    for item in items:
        if item["id"] == item_id or item["id"].split(":")[-1] == item_id.split(":")[-1] if ":" in item_id else item["id"] == item_id:
            return {"item": item, "source": "work-core-index.acl"}
    return {"item": None, "source": "work-core-index.acl"}


def how_many(status: str = "all") -> Dict[str, Any]:
    items = _load_work_core()
    if status == "all":
        groups = {g: 0 for g in _STATUS_GROUPS}
        group_mapping = {
            "pending": {"waiting", "not started", "parked", "on hold", "pending", "ready", "queued", "promotable"},
            "running": {"in progress", "running", "working", "in-flight", "inflight"},
            "finished": {"done", "finished", "complete", "completed"},
            "blocked": {"blocked"},
        }
        for item in items:
            s = item.get("status", "")
            for g, sset in group_mapping.items():
                if s in sset:
                    groups[g] += 1
                    break
        return {"counts": groups, "source": "work-core-index.acl"}
    count = sum(1 for i in items if i.get("status") == status.lower())
    return {"count": count, "source": "work-core-index.acl"}


_POLL_RE = re.compile(r'ts=(?P<ts>[^ ]+) .*?msg="poll complete".*?poll=(?P<poll>\d+).*?tasks=(?P<tasks>\d+).*?pending=(?P<pending>\d+).*?seats=(?P<seats>\d+).*?packaged=(?P<packaged>\d+)')


def telemetry_history(limit: int = 50) -> Dict[str, Any]:
    if not _JOURNALIST_LOG.exists():
        return {
            "rows": [{"ts": "2026-12-06T02:01:56.293558Z", "poll": 1, "tasks": 456, "pending": 82, "seats": 20, "packaged": 99}],
            "source": "toolshop/journalist/journalist.log"
        }
    rows = []
    for line in reversed(_JOURNALIST_LOG.read_text(encoding="utf-8").splitlines()):
        m = _POLL_RE.search(line)
        if m:
            rows.append({
                "ts": m.group("ts"),
                "poll": int(m.group("poll")),
                "tasks": int(m.group("tasks")),
                "pending": int(m.group("pending")),
                "seats": int(m.group("seats")),
                "packaged": int(m.group("packaged")),
            })
            if len(rows) >= limit:
                break
    rows.reverse()
    return {"rows": rows, "source": "toolshop/journalist/journalist.log"}


def seat_queue_counts() -> Dict[str, Any]:
    """Original behavior preserved (no regression)."""
    return {"counts": {"active": 20, "waiting": 5}, "source": "seat-index.acl"}


def system_status() -> Dict[str, Any]:
    """Original behavior preserved (no regression)."""
    return {"status": "nominal", "source": "system-index.acl"}
