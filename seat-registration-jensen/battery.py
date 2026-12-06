#!/usr/bin/env python3
import subprocess
import tempfile
import os
import sys

tool_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, tool_dir)
import main


def run_command(args, cwd):
    result = subprocess.run(
        args, cwd=cwd, capture_output=True, text=True, timeout=30
    )
    return result.returncode, result.stdout, result.stderr


def test_tool_invokable():
    code, out, err = run_command(
        [sys.executable, "main.py"], cwd=tool_dir
    )
    if code != 0:
        return False
    if "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning" not in out:
        return False
    if "fleet-dispatcher.helpers" not in out or "seat-burst.seats" not in out:
        return False
    if "VALIDATION ok" not in out:
        return False
    return True


def test_rows_carry_constraints():
    rows = main.render_rows(main.RECORD)
    text = " ".join(rows).lower()
    required = [
        "max_rpm=40",
        "daily_req_cap=10000",
        "models_perishable=true",
        "reverify_default_before_route=true",
        "failover_only_to_verified=true",
        "free_endpoint_only=true",
    ]
    return all(r in text for r in required)


def test_rate_cap_encoded():
    rows = main.render_rows(main.RECORD)
    text = "\n".join(rows)
    return "max_rpm=40" in text and "daily_req_cap=10000" in text


def test_perishable_guard_encoded():
    rows = main.render_rows(main.RECORD)
    text = "\n".join(rows).lower()
    if not ("reverify_default_before_route=true" in text and "failover_only_to_verified=true" in text):
        return False
    for perished in main.RECORD["never_route"]:
        if perished in text:
            return False
    mutated = dict(main.RECORD)
    mutated["default_model"] = "meta/llama-3.3-70b-instruct"
    problems = main.validate(mutated)
    if not problems or not any("never-route" in p.lower() for p in problems):
        return False
    return True


def test_no_credential_material():
    rows = main.render_rows(main.RECORD)
    return all(not main._contains_credential(r) for r in rows)


def test_apply_idempotent():
    with tempfile.TemporaryDirectory() as tmp:
        idx = os.path.join(tmp, "index.txt")
        code1, _, _ = run_command(
            [sys.executable, "main.py", "--apply", "--index", idx], cwd=tool_dir
        )
        if code1 != 0:
            return False
        before = open(idx).read()
        if before.count("jensen") != 2:
            return False
        code2, _, _ = run_command(
            [sys.executable, "main.py", "--apply", "--index", idx], cwd=tool_dir
        )
        if code2 != 0:
            return False
        after = open(idx).read()
        return before == after


def test_conflict_refused():
    with tempfile.TemporaryDirectory() as tmp:
        idx = os.path.join(tmp, "conflict.txt")
        conflicting = "RTBL:00000099 | fleet-dispatcher.helpers | jensen | ~/different/path.py | other-model | env=FOO max_rpm=10 | 1 | RTG:L00 | OLD@2020 | 2020-01-01T00:00:00Z"
        with open(idx, "w") as f:
            f.write(conflicting + "\n")
        before = open(idx).read()
        code, _, _ = run_command(
            [sys.executable, "main.py", "--apply", "--index", idx], cwd=tool_dir
        )
        if code == 0:
            return False
        after = open(idx).read()
        return before == after


def main_battery():
    tests = {
        "tool_invokable": test_tool_invokable,
        "rows_carry_constraints": test_rows_carry_constraints,
        "apply_idempotent": test_apply_idempotent,
        "conflict_refused": test_conflict_refused,
        "no_credential_material": test_no_credential_material,
        "rate_cap_encoded": test_rate_cap_encoded,
        "perishable_guard_encoded": test_perishable_guard_encoded,
    }
    all_passed = True
    for name, func in tests.items():
        try:
            if func():
                print(f"CASE {name} PASS must")
            else:
                print(f"CASE {name} FAIL must")
                all_passed = False
        except Exception:
            print(f"CASE {name} FAIL must")
            all_passed = False
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main_battery()
