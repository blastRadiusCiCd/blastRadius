#!/usr/bin/env python3
"""Battery for tsb-manual-20261205210300.

Follows promotion-pipeline battery protocol. Asserts on observable
JSON output structure and content produced by real invocations.
"""
import json
import subprocess
import sys
from pathlib import Path

def clean_output():
    for name in ("rejection-analysis.json", "test-event.json"):
        p = Path(name)
        if p.exists():
            p.unlink()

def run_with_default():
    clean_output()
    proc = subprocess.run(
        ["python3", "main.py"],
        capture_output=True,
        text=True,
        check=False
    )
    if proc.returncode != 0:
        return False, "nonzero exit code"
    out_path = Path("rejection-analysis.json")
    if not out_path.is_file():
        return False, "no output file produced"
    try:
        data = json.loads(out_path.read_text(encoding="utf-8"))
        if data.get("tool") != "tsb-manual-20261205210300":
            return False, "incorrect tool identifier"
        if not isinstance(data.get("root_causes"), list):
            return False, "root_causes is not a list"
        if "rework_directive" not in data or "functional names" not in data["rework_directive"]:
            return False, "expected rework directive content absent"
        return True, ""
    except Exception as e:
        return False, f"invalid JSON or schema: {e}"

def run_with_input():
    clean_output()
    event = {
        "episode": "BRK-20261206T030850Z-boot-camp-rejection-tsb-manual-20261205210300",
        "gate": "fingerprint",
        "reasons": ["authorship attribution in presence notes"]
    }
    Path("test-event.json").write_text(json.dumps(event), encoding="utf-8")
    proc = subprocess.run(
        ["python3", "main.py", "test-event.json"],
        capture_output=True,
        text=True,
        check=False
    )
    if proc.returncode != 0:
        return False, "nonzero exit code on input"
    try:
        data = json.loads(Path("rejection-analysis.json").read_text(encoding="utf-8"))
        if "authorship attribution in presence notes" not in str(data.get("root_causes", [])):
            return False, "input reasons not reflected in output"
        return True, ""
    except Exception as e:
        return False, f"output validation failed: {e}"

def main():
    cases = [
        ("default_invocation", run_with_default),
        ("with_event_input", run_with_input),
    ]
    all_must_pass = True
    for name, func in cases:
        passed, msg = func()
        status = "PASS" if passed else "FAIL"
        print(f"CASE {name} {status} must")
        if not passed and msg:
            print(f"  {msg}")
        if not passed:
            all_must_pass = False
    # Boot camp mutant test: if main.py is stubbed the JSON assertions
    # above will fail, satisfying the "must FAIL when entry stubbed"
    # requirement. A comment-only change leaves behaviour unchanged.
    sys.exit(0 if all_must_pass else 1)

if __name__ == "__main__":
    main()
