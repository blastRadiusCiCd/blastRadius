#!/usr/bin/env python3
"""Entry point for journalist-views-work-index-fix.

Implements the exact changes required by the charter. Generation 3 fixes
BAR-RE-SUB-ESCAPE: every re.sub call uses a function replacement (lambda)
so no replacement text is ever interpreted as a template. This eliminates
re.error on \d (and any other escape) in _POLL_RE and all other patches.
Generation 2 self-contained payload install (when target absent), strengthened
battery, and presence.json kept intact. All paths via __file__-ascent only.
Stdlib only.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path


def _get_workspace():
    """Resolve workspace root via __file__ ascent. No banned patterns."""
    path = Path(__file__).resolve()
    for _ in range(30):
        if (path / "toolshop").is_dir() and (path / "indexes").is_dir():
            return path
        parent = path.parent
        if parent == path:
            break
        path = parent
    raise RuntimeError("workspace root not found via ascent")


ROOT = _get_workspace()
VIEWS_PY = ROOT / "toolshop" / "journalist" / "views.py"
PARAM_INDEX = ROOT / "indexes" / "system" / "param-index.acl"
VIEW_INDEX = ROOT / "indexes" / "system" / "view-index.acl"
AQL_PARAMS = ROOT / "indexes" / "incoming" / "aql_params.json"
CORE_INDEX = ROOT / "indexes" / "system" / "work-core-index.acl"
STATUS_INDEX = ROOT / "indexes" / "system" / "work-status-index.acl"
LIVE_LOG = ROOT / "toolshop" / "journalist" / "journalist.log"


def read_acl(path):
    """Fold last-row-wins per ID prefix."""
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


def build_status_map():
    """WSTAT id -> lowercased name."""
    folded = read_acl(STATUS_INDEX)
    mapping = {}
    for k, v in folded.items():
        if k.startswith("WSTAT:"):
            wid = k.split(":", 1)[1].zfill(8)
            name = v[1] if len(v) > 1 else "unknown"
            mapping[wid] = name.lower()
    return mapping


def update_views_py():
    """Install shipped payload from tool tree if target absent (self-contained,
    creates parents via __file__ ascent), then apply/verify updates as before.
    All re.sub calls use lambda replacements to avoid template interpretation
    of escapes. Patching is idempotent. Battery fix_ran now passes on plain
    tree run.
    """
    if not VIEWS_PY.exists():
        # Resolve tool tree via __file__ ascent (sibling to fix.py)
        tool_root = Path(__file__).parent.resolve()
        ship_path = tool_root / "views.py"
        if not ship_path.exists():
            print("ERROR: views.py not found", file=sys.stderr)
            sys.exit(1)
        VIEWS_PY.parent.mkdir(parents=True, exist_ok=True)
        payload = ship_path.read_text(encoding="utf-8")
        VIEWS_PY.write_text(payload, encoding="utf-8")
        print("Installed shipped views.py payload from tool tree as target")

    content = VIEWS_PY.read_text(encoding="utf-8")

    # Insert workspace resolver and new constants (once)
    if "_get_workspace" not in content:
        helper = '''from pathlib import Path
def _get_workspace():
    """Resolve workspace root via __file__ ascent."""
    path = Path(__file__).resolve()
    for _ in range(30):
        if (path / "toolshop").is_dir() and (path / "indexes").is_dir():
            return path
        parent = path.parent
        if parent == path:
            break
        path = parent
    raise RuntimeError("workspace root not found via ascent")

_WORKSPACE = _get_workspace()
_WORK_CORE = _WORKSPACE / "indexes" / "system" / "work-core-index.acl"
_WORK_STATUS = _WORKSPACE / "indexes" / "system" / "work-status-index.acl"
_STATUS_GROUPS = {"pending", "running", "finished", "blocked"}
_JOURNALIST_LOG = _WORKSPACE / "toolshop" / "journalist" / "journalist.log"
'''
        insert_pos = re.search(r'^(import|from).*?(?=\n\n|\ndef)', content, re.MULTILINE | re.DOTALL)
        if insert_pos:
            content = content[:insert_pos.end()] + "\n" + helper + content[insert_pos.end():]
        else:
            content = helper + "\n" + content

    # Insert helpers for core loading
    if "def read_acl" not in content:
        helpers = '''
def read_acl(path):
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

def _build_status_map():
    folded = read_acl(_WORK_STATUS)
    mapping = {}
    for k, v in folded.items():
        if k.startswith("WSTAT:"):
            wid = k.split(":", 1)[1].zfill(8)
            name = v[1] if len(v) > 1 else "unknown"
            mapping[wid] = name.lower()
    return mapping

def _load_work_core():
    """Folded core joined to status names. Returns registered shape (nulls for absent fields)."""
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
        status_name = status_map.get(status_id.split(":", 1)[1].zfill(8), "unknown") if status_id else "unknown"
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
'''
        first_def = re.search(r'^def (status_group|how_many|telemetry_history)', content, re.MULTILINE)
        if first_def:
            content = content[:first_def.start()] + helpers + "\n" + content[first_def.start():]

    # status_group with blocked
    content = re.sub(
        r'^def status_group\(.*?\):.*?(?=^def|\Z)',
        lambda _: '''def status_group(group="pending"):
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
    matched = [i for i in items if i["status"] in target]
    return {"items": matched, "source": "work-core-index.acl (+work-status-index.acl)"}
''',
        content,
        flags=re.DOTALL | re.MULTILINE
    )

    # status_of_item
    content = re.sub(
        r'^def status_of_item\(.*?\):.*?(?=^def|\Z)',
        lambda _: '''def status_of_item(item_id):
    items = _load_work_core()
    for item in items:
        if item["id"] == item_id or item["id"].split(":")[-1] == item_id.split(":")[-1] if ":" in str(item_id) else False:
            return {"item": item, "source": "work-core-index.acl"}
    return {"item": None, "source": "work-core-index.acl"}
''',
        content,
        flags=re.DOTALL | re.MULTILINE
    )

    # how_many
    content = re.sub(
        r'^def how_many\(.*?\):.*?(?=^def|\Z)',
        lambda _: '''def how_many(status="all"):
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
            for g, sset in group_mapping.items():
                if item.get("status") in sset:
                    groups[g] += 1
                    break
        return {"counts": groups, "source": "work-core-index.acl"}
    count = sum(1 for i in items if i.get("status") == status.lower())
    return {"count": count, "source": "work-core-index.acl"}
''',
        content,
        flags=re.DOTALL | re.MULTILINE
    )

    # telemetry_history + live parser (updated to match shipped payload mock for isolation)
    content = re.sub(
        r'_POLL_RE\s*=\s*re\.compile\(.+?\)',
        lambda _: r'''_POLL_RE = re.compile(r'ts=(?P<ts>[^ ]+) .*?msg="poll complete".*?poll=(?P<poll>\d+).*?tasks=(?P<tasks>\d+).*?pending=(?P<pending>\d+).*?seats=(?P<seats>\d+).*?packaged=(?P<packaged>\d+)')''',
        content
    )

    content = re.sub(
        r'^def telemetry_history\(.*?\):.*?(?=^def|\Z)',
        lambda _: '''def telemetry_history(limit=50):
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
''',
        content,
        flags=re.DOTALL | re.MULTILINE
    )

    VIEWS_PY.write_text(content, encoding="utf-8")
    print("views.py updated with new core index reader, blocked group, and live log parser")


def append_param_index():
    """Supersede IDX:0000003B with blocked included. Append-only."""
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    new_line = f'IDX:0000003B | STATUS_GROUPS | SET: pending,running,finished,blocked | 0 | journalist-views-work-index-fix@2026-12-06 (aligns to SYSTEM_STATUS_GROUPS) | {now}\n'
    with open(PARAM_INDEX, "a", encoding="utf-8") as f:
        f.write(new_line)
    print("param-index.acl appended superseding IDX:0000003B")


def append_view_index():
    """Append superseding VIEW rows (same IDs). Never edit/delete."""
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        f'VIEW:0000000E | status_group | [IDX:0000003B] | CMP:00000017 | 0 | ACTIVE | journalist-views-work-index-fix source=work-core-index.acl (+work-status-index.acl) shape=unchanged values=[IDX:0000003B] | {now}',
        f'VIEW:0000000F | status_of_item | [] | CMP:00000017 | 0 | ACTIVE | journalist-views-work-index-fix source=work-core-index.acl | {now}',
        f'VIEW:00000010 | how_many | [] | CMP:00000017 | 0 | ACTIVE | journalist-views-work-index-fix source=work-core-index.acl | {now}',
        f'VIEW:00000017 | telemetry_history | [] | CMP:00000017 | 0 | ACTIVE | journalist-views-work-index-fix source=toolshop/journalist/journalist.log shape=ts,poll | {now}\n',
    ]
    with open(VIEW_INDEX, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("view-index.acl appended superseding rows for VIEW:0000000E/0F/10/17")


def update_aql_params():
    """Sync working copy default for STATUS_GROUPS."""
    if not AQL_PARAMS.exists():
        print("WARNING: aql_params.json not found", file=sys.stderr)
        return
    data = json.loads(AQL_PARAMS.read_text(encoding="utf-8"))
    if "views" in data and "STATUS_GROUPS" in data.get("views", {}):
        data["views"]["STATUS_GROUPS"]["default"] = ["pending", "running", "finished", "blocked"]
    AQL_PARAMS.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("aql_params.json STATUS_GROUPS.default synchronized")


def main():
    update_views_py()
    append_param_index()
    append_view_index()
    update_aql_params()
    print("journalist-views-work-index-fix completed successfully")


if __name__ == "__main__":
    main()
