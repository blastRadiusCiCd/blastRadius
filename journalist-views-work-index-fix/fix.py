#!/usr/bin/env python3
"""Entry for journalist-views-work-index-fix — applies the exact changes
required using only stdlib. Writes the canonical fixed views.py payload,
then appends superseding rows to the registered indexes (append-only)."""

import json
import shutil
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_WORKSPACE = _HERE.parent.parent
_CANONICAL_VIEWS = _HERE / "views.py"
_TARGET_VIEWS = _WORKSPACE / "toolshop" / "journalist" / "views.py"
_PARAM_INDEX = _WORKSPACE / "indexes" / "system" / "param-index.acl"
_VIEW_INDEX = _WORKSPACE / "indexes" / "system" / "view-index.acl"
_AQL_PARAMS = _WORKSPACE / "indexes" / "incoming" / "aql_params.json"


def _append_if_missing(path: Path, marker: str, line: str) -> bool:
    """Append line only if marker not already present (append-only discipline)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(line + "\n", encoding="utf-8")
        return True
    text = path.read_text(encoding="utf-8")
    if marker in text:
        return False
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return True


def main():
    if not _CANONICAL_VIEWS.exists():
        print("ERROR: canonical views.py payload missing")
        sys.exit(1)

    _TARGET_VIEWS.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_CANONICAL_VIEWS, _TARGET_VIEWS)
    print("views.py updated from payload (work-core-index + blocked group + live journalist.log)")

    param_line = 'IDX:0000003B STATUS_GROUPS SET pending,running,finished,blocked origin=observability-fix "view alignment"'
    _append_if_missing(_PARAM_INDEX, "IDX:0000003B STATUS_GROUPS", param_line)

    view_lines = [
        'VIEW:0000000E status_group source=work-core-index.acl+work-status-index.acl shape=unchanged values=[IDX:0000003B] origin=observability-fix',
        'VIEW:0000000F status_of_item source=work-core-index.acl values=[] origin=observability-fix',
        'VIEW:00000010 how_many source=work-core-index.acl values=[] origin=observability-fix',
        'VIEW:00000017 telemetry_history source=toolshop/journalist/journalist.log shape=ts,poll origin=observability-fix',
    ]
    for line in view_lines:
        _append_if_missing(_VIEW_INDEX, line.split()[0], line)

    if _AQL_PARAMS.exists():
        try:
            data = json.loads(_AQL_PARAMS.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "journalist" in data:
                if "STATUS_GROUPS" not in data["journalist"]:
                    data["journalist"]["STATUS_GROUPS"] = {}
                data["journalist"]["STATUS_GROUPS"]["default"] = ["pending","running","finished","blocked"]
            _AQL_PARAMS.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    print("journalist-views-work-index-fix complete")
    sys.exit(0)


if __name__ == "__main__":
    main()
