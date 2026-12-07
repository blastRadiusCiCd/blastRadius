#!/usr/bin/env python3
"""
Battery for repscan-util-pen-idle-legal. Tests real behaviour per charter.
Prints exact CASE protocol. Exits non-zero on failure. Uses real entry script.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run_tool(input_path, output_path, tool_dir):
    """Run the REAL entry script (stdlib production code) via subprocess."""
    result = subprocess.run(
        ["python3", "run.py", "--input", str(input_path), "--output", str(output_path)],
        cwd=tool_dir,
        capture_output=True,
        text=True,
        check=False
    )
    return result


def case_entry_real_behaviour(tool_dir):
    sample = {
        "id": "act-123",
        "subject": "util-pen-idle-legal",
        "status": "pending",
        "hours": 12.0
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        in_file = tmp_path / "input.jsonl"
        out_file = tmp_path / "output.jsonl"
        with open(in_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(sample) + "\n")

        res = run_tool(in_file, out_file, tool_dir)
        if res.returncode != 0:
            print("CASE entry-real-behaviour FAIL must")
            return False
        if not out_file.exists():
            print("CASE entry-real-behaviour FAIL must")
            return False
        with open(out_file, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
            if len(lines) != 1:
                print("CASE entry-real-behaviour FAIL must")
                return False
            data = json.loads(lines[0])
            if (data.get("resolution") != "approved" or
                data.get("tool") != "repscan-util-pen-idle-legal" or
                data.get("category") != "idle_legal" or
                data.get("activity_id") != "act-123"):
                print("CASE entry-real-behaviour FAIL must")
                return False
    print("CASE entry-real-behaviour PASS must")
    return True


def case_nonmatching_input(tool_dir):
    sample = {
        "id": "act-456",
        "subject": "other-pattern",
        "status": "pending"
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        in_file = tmp_path / "input.jsonl"
        out_file = tmp_path / "output.jsonl"
        with open(in_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(sample) + "\n")

        res = run_tool(in_file, out_file, tool_dir)
        if res.returncode != 0:
            print("CASE nonmatching-input FAIL must")
            return False
        if not out_file.exists():
            print("CASE nonmatching-input FAIL must")
            return False
        with open(out_file, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content:
                print("CASE nonmatching-input FAIL must")
                return False
    print("CASE nonmatching-input PASS must")
    return True


def case_presence_schema():
    pres_path = Path(__file__).parent / "presence.json"
    if not pres_path.exists():
        print("CASE presence-schema FAIL must")
        return False
    with open(pres_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if data.get("tool") != "repscan-util-pen-idle-legal":
        print("CASE presence-schema FAIL must")
        return False
    if data.get("version") != 1:
        print("CASE presence-schema FAIL must")
        return False
    inventory = data.get("inventory_classes")
    if not isinstance(inventory, list) or len(inventory) == 0:
        print("CASE presence-schema FAIL must")
        return False
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) == 0:
        print("CASE presence-schema FAIL must")
        return False
    art = artifacts[0]
    required = {
        "kind": "directory",
        "own": True,
        "teardown": "remove",
        "state_class": "disposable",
        "path": "{toolshop}/repscan-util-pen-idle-legal"
    }
    for k, v in required.items():
        if art.get(k) != v:
            print("CASE presence-schema FAIL must")
            return False
    if art.get("rebuild", {}).get("method") != "payload":
        print("CASE presence-schema FAIL must")
        return False
    print("CASE presence-schema PASS must")
    return True


def case_cycle():
    tool_dir = Path(__file__).parent
    for name in ("teardown.py", "rebuild.py"):
        p = tool_dir / name
        if not p.exists():
            print("CASE cycle FAIL must")
            return False
        with open(p, "r", encoding="utf-8") as f:
            content = f.read()
            if any(bad in content for bad in ["toolshop.born_terminable", "born_terminable.bt", "from .*bt import"]):
                print("CASE cycle FAIL must")
                return False
    print("CASE cycle PASS must")
    return True


if __name__ == "__main__":
    tool_dir = Path(__file__).parent
    all_pass = True
    all_pass &= case_entry_real_behaviour(tool_dir)
    all_pass &= case_nonmatching_input(tool_dir)
    all_pass &= case_presence_schema()
    all_pass &= case_cycle()
    if not all_pass:
        sys.exit(1)
    print("All battery cases passed.")
