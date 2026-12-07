#!/usr/bin/env python3
"""Battery test exercising the real behavior of repscan-util-seat-heartbeat-none."""
import subprocess
import json
import sys
import os
import tempfile
import shutil


def locate_bt() -> str:
    if os.environ.get("BT_ROOT"):
        bt_root = os.environ["BT_ROOT"]
        for variant in ["home", ""]:
            path_parts = [bt_root]
            if variant:
                path_parts.append(variant)
            path_parts.extend(["workspace", "toolshop", "born-terminable", "bt.py"])
            candidate = os.path.join(*path_parts)
            if os.path.exists(candidate):
                return candidate
    here = os.path.dirname(os.path.abspath(__file__))
    toolshop = os.path.dirname(here)
    candidate = os.path.join(toolshop, "born-terminable", "bt.py")
    if os.path.exists(candidate):
        return candidate
    current = here
    while True:
        current = os.path.dirname(current)
        candidate = os.path.join(current, "born-terminable", "bt.py")
        if os.path.exists(candidate):
            return candidate
        if current == os.path.dirname(current):
            break
    raise RuntimeError("bt.py not found via BT_ROOT or ascent")


def run_tool(input_data: str) -> str:
    result = subprocess.run(
        [sys.executable, "main.py"],
        input=input_data,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print("Tool subprocess failed", file=sys.stderr)
        sys.exit(1)
    return result.stdout.strip()


def case_entry_real_behaviour():
    test_input = {
        "kind": "utilization-activity",
        "subject": "util-seat-heartbeat-none",
        "seat_id": "seat-xyz789",
        "timestamp": "2026-12-05T14:30:00Z",
        "value": 0
    }
    input_str = json.dumps(test_input) + "\n"
    output_str = run_tool(input_str)
    try:
        output = json.loads(output_str)
        assert output.get("category") == "no_heartbeat"
        assert output.get("status") == "classified"
        assert output.get("processed_by") == "repscan-util-seat-heartbeat-none"
        assert output.get("fingerprint") == "7e8062a1e49ae96e"
        assert output.get("tool") == "repscan-util-seat-heartbeat-none"
        print("CASE entry-real-behaviour PASS must")
    except Exception as e:
        print("CASE entry-real-behaviour FAIL must")
        print("Failure evidence:", str(e), file=sys.stderr)
        sys.exit(1)


def case_nonmatching_input():
    test_input = {
        "kind": "utilization-activity",
        "subject": "util-cpu-high",
        "fingerprint": "a1b2c3d4e5f67890",
        "value": 87
    }
    input_str = json.dumps(test_input) + "\n"
    output_str = run_tool(input_str)
    try:
        output = json.loads(output_str)
        assert output.get("subject") == "util-cpu-high"
        assert output.get("category") is None or "category" not in output
        assert output.get("processed_by") != "repscan-util-seat-heartbeat-none"
        print("CASE nonmatching-input PASS must")
    except Exception as e:
        print("CASE nonmatching-input FAIL must")
        print("Failure evidence:", str(e), file=sys.stderr)
        sys.exit(1)


def case_presence_schema():
    try:
        with open("presence.json") as f:
            presence = json.load(f)
        assert presence.get("tool") == "repscan-util-seat-heartbeat-none"
        assert presence.get("version") == 1
        assert isinstance(presence.get("inventory_classes"), list)
        assert len(presence["inventory_classes"]) > 0
        assert isinstance(presence.get("artifacts"), list)
        assert len(presence["artifacts"]) > 0
        artifact = presence["artifacts"][0]
        assert artifact.get("kind") == "directory"
        assert artifact.get("own") is True
        assert artifact.get("teardown") == "remove"
        assert artifact.get("state_class") == "disposable"
        assert artifact.get("path") == "{toolshop}/repscan-util-seat-heartbeat-none"
        assert artifact.get("rebuild", {}).get("method") == "payload"
        print("CASE presence-schema PASS must")
    except Exception as e:
        print("CASE presence-schema FAIL must")
        print("Failure evidence:", str(e), file=sys.stderr)
        sys.exit(1)


def case_cycle():
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        bt_path = locate_bt()
        with tempfile.TemporaryDirectory() as tmp_root:
            workspace_dir = os.path.join(tmp_root, "workspace")
            toolshop_dir = os.path.join(workspace_dir, "toolshop")
            bt_dir = os.path.join(toolshop_dir, "born-terminable")
            os.makedirs(bt_dir)
            shutil.copy2(bt_path, os.path.join(bt_dir, "bt.py"))
            tool_dir = os.path.join(toolshop_dir, "repscan-util-seat-heartbeat-none")
            shutil.copytree(here, tool_dir)
            env = os.environ.copy()
            env["BT_ROOT"] = tmp_root
            bt_exec = os.path.join(bt_dir, "bt.py")
            validate_res = subprocess.run(
                [sys.executable, bt_exec, "validate", tool_dir],
                env=env,
                capture_output=True,
                text=True,
                check=False
            )
            if validate_res.returncode != 0:
                raise AssertionError(f"validate failed: {validate_res.stderr.strip()}")
            teardown_res = subprocess.run(
                [sys.executable, os.path.join(tool_dir, "teardown.py")],
                env=env,
                cwd=tool_dir,
                capture_output=True,
                text=True,
                check=False
            )
            if teardown_res.returncode > 1:
                raise AssertionError(f"teardown wrapper failed: {teardown_res.stderr.strip()}")
            rebuild_res = subprocess.run(
                [sys.executable, os.path.join(tool_dir, "rebuild.py")],
                env=env,
                cwd=tool_dir,
                capture_output=True,
                text=True,
                check=False
            )
            if rebuild_res.returncode > 1:
                raise AssertionError(f"rebuild wrapper failed: {rebuild_res.stderr.strip()}")
            print("CASE cycle PASS must")
    except Exception as e:
        print("CASE cycle FAIL must")
        print("Failure evidence:", str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    case_entry_real_behaviour()
    case_nonmatching_input()
    case_presence_schema()
    case_cycle()

