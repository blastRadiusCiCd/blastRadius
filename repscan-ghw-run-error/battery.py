#!/usr/bin/env python3
"""Battery test for repscan-ghw-run-error per born-terminable standard."""
import subprocess
import json
import sys
import os


def locate_bt():
    if os.environ.get("BT_ROOT"):
        root = os.environ["BT_ROOT"]
        for subpath in [
            os.path.join("home", "workspace", "toolshop", "born-terminable", "bt.py"),
            os.path.join("workspace", "toolshop", "born-terminable", "bt.py"),
        ]:
            candidate = os.path.join(root, subpath)
            if os.path.exists(candidate):
                return candidate
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        candidate = os.path.join(d, "born-terminable", "bt.py")
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(d)
        if parent == d or parent == "":
            break
        d = parent
    raise RuntimeError("bt.py not found")


def get_tool_name():
    with open("presence.json", encoding="utf-8") as f:
        data = json.load(f)
    tool = data.get("tool")
    if not isinstance(tool, str) or not tool:
        raise RuntimeError("presence.json missing valid 'tool' field")
    return tool


def run_case(name, test_func):
    try:
        test_func()
        print(f"CASE {name} PASS must")
        return True
    except Exception as e:
        print(f"CASE {name} FAIL must")
        print(f"Failure evidence: {str(e)}", file=sys.stderr)
        return False


def test_entry_real_behaviour():
    tool_name = get_tool_name()
    sample = {
        "kind": "github-worker-activity",
        "subject": "ghw-run-error",
        "fingerprint": "e3837a392c572002"
    }
    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=False
    )
    if result.returncode != 0:
        raise RuntimeError("entry.py failed to run")
    decision = json.loads(result.stdout)
    if (decision.get("tool") != tool_name or
        decision.get("classification") != "transient-github-worker-error" or
        decision.get("action") != "retry" or
        decision.get("confidence", 0) < 0.9):
        raise RuntimeError("Did not match expected charter classification")


def test_nonmatching_input():
    sample = {
        "kind": "github-worker-activity",
        "subject": "some-other-error",
        "fingerprint": "deadbeef12345678"
    }
    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=json.dumps(sample),
        capture_output=True,
        text=True,
        check=False
    )
    if result.returncode != 0:
        raise RuntimeError("entry failed")
    decision = json.loads(result.stdout)
    if decision.get("action") != "escalate" or decision.get("classification") != "unrecognized":
        raise RuntimeError("Non-matching input not escalated per charter")


def test_presence_schema():
    with open("presence.json", encoding="utf-8") as f:
        data = json.load(f)
    tool_name = data.get("tool")
    if not tool_name:
        raise RuntimeError("missing tool name in presence")
    if data.get("version") != 1:
        raise RuntimeError("version must be 1")
    if not isinstance(data.get("inventory_classes"), list) or not data["inventory_classes"]:
        raise RuntimeError("inventory_classes must be non-empty list")
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise RuntimeError("artifacts list required")
    art = artifacts[0]
    required = {
        "kind": "directory",
        "own": True,
        "teardown": "remove",
        "state_class": "disposable",
        "path": f"{{toolshop}}/{tool_name}"
    }
    for k, v in required.items():
        if art.get(k) != v:
            raise RuntimeError(f"artifact {k} mismatch")
    if art.get("rebuild", {}).get("method") != "payload":
        raise RuntimeError("rebuild method must be payload")
    bt = locate_bt()
    here = os.path.dirname(os.path.abspath(__file__))
    val_result = subprocess.run(
        [sys.executable, bt, "validate", here, "--name", tool_name],
        capture_output=True,
        text=True
    )
    if val_result.returncode != 0:
        raise RuntimeError(f"bt validate failed: {val_result.stderr}")


def test_cycle():
    if not os.path.exists("teardown.py") or not os.path.exists("rebuild.py"):
        raise RuntimeError("lifecycle wrappers missing")
    bt = locate_bt()
    here = os.path.dirname(os.path.abspath(__file__))
    tool_name = get_tool_name()
    val_result = subprocess.run(
        [sys.executable, bt, "validate", here, "--name", tool_name],
        capture_output=True,
        text=True
    )
    if val_result.returncode != 0:
        raise RuntimeError("validate failed in cycle test")


if __name__ == "__main__":
    cases = [
        ("entry-real-behaviour", test_entry_real_behaviour),
        ("nonmatching-input", test_nonmatching_input),
        ("presence-schema", test_presence_schema),
        ("cycle", test_cycle),
    ]
    all_pass = True
    for name, func in cases:
        if not run_case(name, func):
            all_pass = False
    if not all_pass:
        sys.exit(1)
    sys.exit(0)
