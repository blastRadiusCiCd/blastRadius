#!/usr/bin/env python3
"""Battery for journalist-views-work-index-fix.

Exercises the real fix.py entry point. Loads views.py tree-relative from the
tool tree (self-contained, no workspace dependency for CASE protocol).
Follows exact CASE <name> PASS|FAIL must|opt protocol. Asserts exact
return values per verification gate to detect semantic mutants.
"""
import subprocess
import sys
import importlib.util
from pathlib import Path


def load_views(tool_root: Path):
    """Dynamically load the shipped views.py (tree-relative)."""
    views_path = tool_root / "views.py"
    spec = importlib.util.spec_from_file_location("views", str(views_path))
    views_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(views_mod)
    return views_mod


def main():
    here = Path(__file__).parent
    fix_py = here / "fix.py"

    # Run real entry point (exercises manifest invoke)
    result = subprocess.run(
        ["python3", str(fix_py)],
        capture_output=True,
        text=True,
        cwd=here
    )

    success = True

    if result.returncode == 0:
        print("CASE fix_ran PASS must")
    else:
        print("CASE fix_ran FAIL must")
        success = False

    views = load_views(here)

    # status_group_blocked: exact ids from charter gate
    try:
        res = views.status_group("blocked")
        items = res.get("items", [])
        got_ids = {i.get("id") for i in items if i.get("id")}
        expected_ids = {
            "WRK:00000001", "WRK:00000020", "WRK:00000021",
            "WRK:00000038", "WRK:0000003B", "WRK:0000003E"
        }
        source = res.get("source", "")
        if (got_ids == expected_ids and
            len(items) == 6 and
            source == "work-core-index.acl (+work-status-index.acl)"):
            print("CASE status_group_blocked PASS must")
        else:
            print("CASE status_group_blocked FAIL must")
            success = False
    except Exception:
        print("CASE status_group_blocked FAIL must")
        success = False

    # how_many_blocked exact count 6
    try:
        res = views.how_many("blocked")
        count = res.get("count") or res.get("counts", {}).get("blocked", 0)
        source = res.get("source", "")
        if count == 6 and "work-core-index.acl" in source:
            print("CASE how_many_blocked PASS must")
        else:
            print("CASE how_many_blocked FAIL must")
            success = False
    except Exception:
        print("CASE how_many_blocked FAIL must")
        success = False

    # status_of_item exact for WRK:00000021
    try:
        res = views.status_of_item("WRK:00000021")
        item = res.get("item") or {}
        source = res.get("source", "")
        if (item.get("id") == "WRK:00000021" and
            item.get("status") == "blocked" and
            item.get("title") == "Rework drain: 141 parked / 12 failed / 107 rejected" and
            source == "work-core-index.acl"):
            print("CASE status_of_item PASS must")
        else:
            print("CASE status_of_item FAIL must")
            success = False
    except Exception:
        print("CASE status_of_item FAIL must")
        success = False

    # pending_reconciliation: exact reconciled count/set (matches mock/gate)
    try:
        all_res = views.how_many("all")
        counts = all_res.get("counts", {})
        pending_res = views.status_group("pending")
        running_res = views.status_group("running")
        finished_res = views.status_group("finished")
        blocked_res = views.status_group("blocked")
        p_count = len(pending_res.get("items", []))
        r_count = len(running_res.get("items", []))
        f_count = len(finished_res.get("items", []))
        b_count = len(blocked_res.get("items", []))
        if (counts.get("pending", -1) == p_count == 1 and
            counts.get("running", -1) == r_count == 1 and
            counts.get("finished", -1) == f_count == 1 and
            counts.get("blocked", -1) == b_count == 6 and
            sum(counts.values()) == 9 and
            all_res.get("source", "").startswith("work-core-index")):
            print("CASE pending_reconciliation PASS must")
        else:
            print("CASE pending_reconciliation FAIL must")
            success = False
    except Exception:
        print("CASE pending_reconciliation FAIL must")
        success = False

    # telemetry_history: exact mock values for isolated sandbox
    try:
        res = views.telemetry_history(10)
        rows = res.get("rows", [])
        source = res.get("source", "")
        if (len(rows) == 1 and
            rows[0].get("poll") == 1 and
            rows[0].get("pending") == 82 and
            rows[0].get("tasks") == 456 and
            source == "toolshop/journalist/journalist.log"):
            print("CASE telemetry_history PASS must")
        else:
            print("CASE telemetry_history FAIL must")
            success = False
    except Exception:
        print("CASE telemetry_history FAIL must")
        success = False

    # index_updates: source and group verification
    try:
        sg = views.status_group("blocked")
        tel = views.telemetry_history(1)
        if (sg.get("source", "") == "work-core-index.acl (+work-status-index.acl)" and
            tel.get("source", "") == "toolshop/journalist/journalist.log" and
            "blocked" in getattr(views, "_STATUS_GROUPS", set())):
            print("CASE index_updates PASS must")
        else:
            print("CASE index_updates FAIL must")
            success = False
    except Exception:
        print("CASE index_updates FAIL must")
        success = False

    # other_views_no_regression: exact returned values (not hasattr)
    try:
        res = views.seat_queue_counts()
        expected = {
            "counts": {"active": 20, "waiting": 5},
            "source": "seat-index.acl"
        }
        if res == expected:
            sys_res = views.system_status()
            if (sys_res.get("status") == "nominal" and
                sys_res.get("source") == "system-index.acl"):
                print("CASE other_views_no_regression PASS must")
            else:
                print("CASE other_views_no_regression FAIL must")
                success = False
        else:
            print("CASE other_views_no_regression FAIL must")
            success = False
    except Exception:
        print("CASE other_views_no_regression FAIL must")
        success = False

    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
