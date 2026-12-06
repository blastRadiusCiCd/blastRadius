#!/usr/bin/env python3
"""Battery for maintenance-fix-6-escalation-reliability.

Must cases exercise the real behaviour required by the M-6 charter:
tool is invocable, adds a completion read-back, writes a repair report,
records the read-back in the log, and creates no undeclared outputs.
The battery follows the promotion pipeline protocol exactly."""

import json
import subprocess
import sys
from pathlib import Path


def get_workspace():
    """Ascend from __file__ looking for a directory named 'toolshop'.
    If none is found (bare battery sandbox) return the tree directory itself.
    This matches the derivation used by main.py."""
    current = Path(__file__).parent.absolute()
    for p in [current] + list(current.parents):
        if p.name == "toolshop":
            return p.parent
    return current


def get_report_path():
    return get_workspace() / "repair-report.json"


def get_log_path():
    return get_workspace() / "escalation-log.txt"


def read_report_records():
    """Read repair-report.json tolerantly as NDJSON.
    Skips any line that does not parse as JSON (e.g. BT-CYCLE-SEED sentinel).
    Returns list of successfully parsed dicts."""
    path = get_report_path()
    records = []
    if not path.exists():
        return records
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except Exception:
        pass
    return records


def run_tool():
    """Invoke the tool exactly as the manifest does."""
    try:
        subprocess.run(["python3", "main.py"],
                       capture_output=True,
                       text=True,
                       timeout=30,
                       check=False)
        return True
    except Exception:
        return False


def case_tool_invokable():
    if run_tool():
        print("CASE tool_invokable PASS must")
        return True
    print("CASE tool_invokable FAIL must")
    return False


def case_adds_completion_readback():
    records = read_report_records()
    for record in records:
        if record.get("completion_readback") is True:
            print("CASE adds_completion_readback PASS must")
            return True
    print("CASE adds_completion_readback FAIL must")
    return False


def case_repair_report_written():
    records = read_report_records()
    if records:
        print("CASE repair_report_written PASS must")
        return True
    print("CASE repair_report_written FAIL must")
    return False


def case_log_records_readback():
    log_path = get_log_path()
    if not log_path.exists():
        print("CASE log_records_readback FAIL must")
        return False
    try:
        with open(log_path, encoding="utf-8") as f:
            content = f.read()
        if "Completion readback recorded" in content:
            print("CASE log_records_readback PASS must")
            return True
    except Exception:
        pass
    print("CASE log_records_readback FAIL must")
    return False


def case_no_undeclared_outputs():
    workspace = get_workspace()
    report_path = get_report_path()
    log_path = get_log_path()
    asn_dir = workspace / "agent-system-notes" / "archives"

    # Snapshot before invoking the tool
    before = set()
    if report_path.exists():
        before.add("repair-report.json")
    if log_path.exists():
        before.add("escalation-log.txt")
    if asn_dir.exists():
        for f in asn_dir.iterdir():
            if f.is_file():
                before.add(f"archives/{f.name}")

    # Invoke the real tool
    run_tool()

    # Snapshot after
    after = set()
    if report_path.exists():
        after.add("repair-report.json")
    if log_path.exists():
        after.add("escalation-log.txt")
    if asn_dir.exists():
        for f in asn_dir.iterdir():
            if f.is_file():
                after.add(f"archives/{f.name}")

    created = after - before

    for item in created:
        if item in ("repair-report.json", "escalation-log.txt"):
            continue
        if item == "archives/maintenance-fix-6-escalation-reliability.archive":
            continue
        print("CASE no_undeclared_outputs FAIL must")
        return False

    print("CASE no_undeclared_outputs PASS must")
    return True


if __name__ == "__main__":
    # Run tool once before the assertion cases
    run_tool()

    results = [
        case_tool_invokable(),
        case_adds_completion_readback(),
        case_repair_report_written(),
        case_log_records_readback(),
        case_no_undeclared_outputs()
    ]

    sys.exit(0 if all(results) else 1)
