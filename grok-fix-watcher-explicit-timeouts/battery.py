#!/usr/bin/env python3
"""Battery for grok-fix-watcher-explicit-timeouts.

Prints exactly one CASE line per case. Exits 0 only when every must case
passes. Uses hermetic sandboxes that copy the tree's own main.py, stage
tables inside the sandbox, and invoke it via subprocess so discovery always
finds the staged table. Survives cosmetic main.py changes and fails on
semantic stub.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


TREE = Path(__file__).resolve().parent


def make_sandbox() -> Path:
    """Create fresh sandbox with toolshop layout, empty home, and copied main.py."""
    sb = Path(tempfile.mkdtemp(prefix="ts-battery-"))
    (sb / "toolshop" / "trigger-substrate").mkdir(parents=True)
    (sb / "home").mkdir()
    shutil.copy2(TREE / "main.py", sb / "main.py")
    return sb


def stage_table(sb: Path, data_bytes: bytes) -> Path:
    """Write table bytes into the sandbox at the location main.py will discover."""
    table_path = sb / "toolshop" / "trigger-substrate" / "triggers.json"
    table_path.write_bytes(data_bytes)
    return table_path


def run_tool(sb: Path) -> subprocess.CompletedProcess:
    """Run the tree's own main.py (copied to sandbox root) with production-like env."""
    env = os.environ.copy()
    env.update({
        "HOME": str(sb / "home"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": "C.UTF-8",
        "TOOLSHOP_NOLOG": "1",
    })
    return subprocess.run(
        [sys.executable, str(sb / "main.py")],
        cwd=str(sb),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def get_production_bytes() -> bytes:
    """Obtain production table bytes: ascent first (finds live table in cycle sandbox),
    then fallback to real_table_extract.json to build minimal valid table.
    """
    current = TREE.resolve()
    visited = set()
    for _ in range(30):
        curr_str = str(current)
        if curr_str in visited:
            break
        visited.add(curr_str)
        candidate = current / "trigger-substrate" / "triggers.json"
        if candidate.is_file():
            return candidate.read_bytes()
        if current.parent == current:
            break
        current = current.parent

    extract_path = TREE / "real_table_extract.json"
    extract = json.loads(extract_path.read_text(encoding="utf-8"))
    tools = {
        name: {"timeout_seconds": value, "enabled": True}
        for name, value in extract["tools"].items()
    }
    table = {"tools": tools, "version": 1}
    return (json.dumps(table, indent=2) + "\n").encode("utf-8")


def case_adds_missing_timeout() -> bool:
    # Run 1: dict shape
    sb = make_sandbox()
    fixture = {
        "version": 1,
        "tools": {
            "pipeline-test": {
                "command": ["python3", "-c", "pass"],
                "enabled": True,
                "timeout_seconds": 9999
            },
            "simple-tool": {
                "command": ["echo", "hi"],
                "enabled": True
            },
            "feeder-x": {
                "timeout_seconds": "450"
            },
            "steady-tool": {
                "timeout_seconds": 300
            }
        }
    }
    data_bytes = (json.dumps(fixture, indent=2) + "\n").encode("utf-8")
    table_path = stage_table(sb, data_bytes)
    proc = run_tool(sb)
    if proc.returncode != 0 or "CHANGED" not in proc.stdout:
        print("CASE adds-missing-timeout FAIL must")
        return False
    updated = json.loads(table_path.read_text(encoding="utf-8"))
    t = updated["tools"]
    if (t["pipeline-test"].get("timeout_seconds") != 450 or
            t["simple-tool"].get("timeout_seconds") != 180 or
            t["feeder-x"].get("timeout_seconds") != 450 or
            t["steady-tool"].get("timeout_seconds") != 300):
        print("CASE adds-missing-timeout FAIL must")
        return False

    # Run 2: list shape
    sb = make_sandbox()
    fixture = {
        "version": 1,
        "tools": [
            {"name": "sweep-y", "timeout_seconds": None},
            {"name": "plain", "timeout_seconds": 5}
        ]
    }
    data_bytes = (json.dumps(fixture, indent=2) + "\n").encode("utf-8")
    table_path = stage_table(sb, data_bytes)
    proc = run_tool(sb)
    if proc.returncode != 0 or "CHANGED" not in proc.stdout:
        print("CASE adds-missing-timeout FAIL must")
        return False
    updated = json.loads(table_path.read_text(encoding="utf-8"))
    for entry in updated["tools"]:
        name = entry.get("name")
        ts = entry.get("timeout_seconds")
        if name == "sweep-y" and ts != 450:
            print("CASE adds-missing-timeout FAIL must")
            return False
        if name == "plain" and ts != 180:
            print("CASE adds-missing-timeout FAIL must")
            return False

    print("CASE adds-missing-timeout PASS must")
    return True


def case_real_table_has_explicit_timeouts() -> bool:
    sb = make_sandbox()
    prod_bytes = get_production_bytes()
    table_path = stage_table(sb, prod_bytes)
    before = table_path.read_bytes()
    proc = run_tool(sb)
    after = table_path.read_bytes()
    if (proc.returncode != 0 or
            "UNCHANGED" not in proc.stdout or
            before != after):
        print("CASE real-table-has-explicit-timeouts FAIL must")
        return False

    data = json.loads(after.decode("utf-8"))
    tools_section = data.get("tools")
    if isinstance(tools_section, dict):
        for cfg in tools_section.values():
            if isinstance(cfg, dict):
                ts = cfg.get("timeout_seconds")
                if not isinstance(ts, int) or not (10 <= ts <= 900):
                    print("CASE real-table-has-explicit-timeouts FAIL must")
                    return False
    elif isinstance(tools_section, list):
        for entry in tools_section:
            if isinstance(entry, dict):
                ts = entry.get("timeout_seconds")
                if not isinstance(ts, int) or not (10 <= ts <= 900):
                    print("CASE real-table-has-explicit-timeouts FAIL must")
                    return False

    print("CASE real-table-has-explicit-timeouts PASS must")
    return True


def case_idempotent_when_correct() -> bool:
    sb = make_sandbox()
    fixture = {
        "version": 1,
        "tools": {
            "pipeline-consumer": {
                "command": ["python3", "consumer.py"],
                "enabled": True,
                "timeout_seconds": 450
            },
            "normal-tool": {
                "command": ["echo", "ok"],
                "enabled": True,
                "timeout_seconds": 180
            },
            "arch-index": {
                "enabled": True,
                "timeout_seconds": 600
            },
            "kick-runner-heal": {
                "enabled": True,
                "timeout_seconds": 120
            }
        }
    }
    data_bytes = (json.dumps(fixture, indent=2) + "\n").encode("utf-8")
    table_path = stage_table(sb, data_bytes)
    original = table_path.read_bytes()

    for _ in range(2):
        proc = run_tool(sb)
        if proc.returncode != 0 or "UNCHANGED" not in proc.stdout:
            print("CASE idempotent-when-correct FAIL must")
            return False

    after = table_path.read_bytes()
    if original != after:
        print("CASE idempotent-when-correct FAIL must")
        return False

    print("CASE idempotent-when-correct PASS must")
    return True


def main():
    must_cases = [
        case_adds_missing_timeout,
        case_real_table_has_explicit_timeouts,
        case_idempotent_when_correct,
    ]
    passed = sum(1 for case_fn in must_cases if case_fn())
    sys.exit(0 if passed == len(must_cases) else 1)


if __name__ == "__main__":
    main()
