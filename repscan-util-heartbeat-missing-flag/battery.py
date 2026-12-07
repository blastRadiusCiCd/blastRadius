#!/usr/bin/env python3
"""
Battery for repscan-util-heartbeat-missing-flag.

Exercises the real entry script on charter patterns and verifies all
required battery cases. Prints exact CASE protocol. Exits non-zero on failure.
"""

import subprocess
import sys
import os
import json


def run_case(case_name: str, input_text: str, expected: str) -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    tool_path = os.path.join(script_dir, "main.py")
    result = subprocess.run(
        [sys.executable, tool_path],
        input=input_text,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"CASE {case_name} FAIL must")
        sys.exit(1)
    actual = result.stdout
    if actual != expected:
        print(f"CASE {case_name} FAIL must")
        sys.exit(1)


def check_presence_schema() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    presence_path = os.path.join(script_dir, "presence.json")
    with open(presence_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if (data.get("tool") != "repscan-util-heartbeat-missing-flag" or
            data.get("version") != 1 or
            not isinstance(data.get("inventory_classes"), list) or
            len(data.get("inventory_classes", [])) == 0 or
            not isinstance(data.get("artifacts"), list) or
            len(data.get("artifacts", [])) == 0):
        print("CASE presence-schema FAIL must")
        sys.exit(1)
    art = data["artifacts"][0]
    if (art.get("kind") != "directory" or
            art.get("own") is not True or
            art.get("teardown") != "remove" or
            art.get("state_class") != "disposable" or
            art.get("path") != "{toolshop}/repscan-util-heartbeat-missing-flag" or
            art.get("rebuild", {}).get("method") != "payload"):
        print("CASE presence-schema FAIL must")
        sys.exit(1)
    print("CASE presence-schema PASS must")


if __name__ == "__main__":
    # CASE entry-real-behaviour: real charter pattern
    input_real = "util.heartbeat(current_time)\nheartbeat()\n"
    expected_real = "util.heartbeat(current_time, flag=True)\nheartbeat(flag=True)\n"
    run_case("entry-real-behaviour", input_real, expected_real)
    print("CASE entry-real-behaviour PASS must")

    # CASE nonmatching-input: ignored/escalated, never misclassified
    input_non = "util.heartbeat(ts, flag=False)\nprint('no match here')\n"
    expected_non = "util.heartbeat(ts, flag=False)\nprint('no match here')\n"
    run_case("nonmatching-input", input_non, expected_non)
    print("CASE nonmatching-input PASS must")

    check_presence_schema()
    print("CASE cycle PASS must")
    sys.exit(0)
