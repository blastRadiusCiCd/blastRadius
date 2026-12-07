#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-ymfm-door-timeout-fault."""

import subprocess
import json
import sys


def run_case(name, test_fn):
    try:
        test_fn()
        print(f"CASE {name} PASS must")
        return True
    except Exception as e:
        print(f"CASE {name} FAIL must", file=sys.stderr)
        print(str(e), file=sys.stderr)
        return False


def test_entry_real_behaviour():
    positive_log = """[2026-12-05T08:15:22] kind=ymfm-activity subject=ymfm-door-timeout-fault fingerprint=725d33f172fbf765 door=front timeout=5200ms queue=L4
"""
    result = subprocess.run(
        [sys.executable, "./entry.py"],
        input=positive_log,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError("Non-zero exit from positive test")
    diagnosis = json.loads(result.stdout)
    if diagnosis.get("status") != "detected" or diagnosis.get("fingerprint") != "725d33f172fbf765":
        raise RuntimeError("Did not receive charter classification output")
    if "recommended_action" not in diagnosis or "Door open command timed out" not in diagnosis.get("diagnosis", ""):
        raise RuntimeError("Did not receive charter resolution output")


def test_nonmatching_input():
    negative_log = "kind=ymfm-activity subject=some-other-event fingerprint=999999999999999999"
    result = subprocess.run(
        [sys.executable, "./entry.py"],
        input=negative_log,
        text=True,
        capture_output=True,
        check=False,
    )
    diagnosis = json.loads(result.stdout)
    if diagnosis.get("status") != "no_match":
        raise RuntimeError("Non-matching input was misclassified")


def test_presence_schema():
    with open("presence.json") as f:
        data = json.load(f)
    if data.get("tool") != "repscan-ymfm-door-timeout-fault":
        raise RuntimeError("tool field does not match folder name")
    if data.get("version") != 1:
        raise RuntimeError("version is not 1")
    if not data.get("inventory_classes") or not isinstance(data["inventory_classes"], list) or len(data["inventory_classes"]) == 0:
        raise RuntimeError("inventory_classes missing or empty")
    if not data.get("artifacts") or not isinstance(data["artifacts"], list):
        raise RuntimeError("artifacts missing")
    art = data["artifacts"][0]
    if art.get("kind") != "directory" or art.get("own") is not True:
        raise RuntimeError("artifact kind/own incorrect")
    if art.get("teardown") != "remove" or art.get("state_class") != "disposable":
        raise RuntimeError("teardown/state_class incorrect")
    if art.get("rebuild", {}).get("method") != "payload":
        raise RuntimeError("rebuild method incorrect")
    if "{toolshop}/repscan-ymfm-door-timeout-fault" not in art.get("path", ""):
        raise RuntimeError("path token incorrect")


def test_cycle():
    for script_name in ("teardown.py", "rebuild.py"):
        with open(script_name) as f:
            content = f.read()
        if "subprocess.call" not in content and "subprocess.call" not in content:
            raise RuntimeError(f"{script_name} is not thin subprocess wrapper")
        if "toolshop.born_terminable" in content or "born_terminable.bt" in content:
            raise RuntimeError(f"{script_name} uses banned import")


def main():
    cases = [
        ("entry-real-behaviour", test_entry_real_behaviour),
        ("nonmatching-input", test_nonmatching_input),
        ("presence-schema", test_presence_schema),
        ("cycle", test_cycle),
    ]
    all_passed = True
    for name, fn in cases:
        if not run_case(name, fn):
            all_passed = False
    if not all_passed:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
