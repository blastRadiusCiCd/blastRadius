#!/usr/bin/env python3
"""Battery for work-type-registration-env-repair.

Exercises real register.py behaviour in the seed and idempotent cases.
The presence-validates case reads the tool name from presence.json and
invokes bt.py validate with --name so the check is layout-independent
(works in both a correctly-named folder and the boot-camp folder named
'tree'). Follows the promotion-pipeline battery protocol exactly.
"""

import json
import subprocess
import sys
from pathlib import Path


def find_bt() -> Path:
    """Locate the born-terminable engine via __file__ ascent only."""
    p = Path(__file__).resolve().parent
    while p != p.parent:
        candidate = p / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        p = p.parent
    raise RuntimeError("bt.py not found via __file__ ascent")


def run_register() -> Path:
    """Run the real entry point and return path to the seed it wrote."""
    seed = Path("work-type-launch-environment-repair.seed.json")
    if seed.exists():
        seed.unlink()
    rc = subprocess.call([sys.executable, "register.py"])
    if rc != 0:
        raise RuntimeError("register.py exited non-zero")
    if not seed.exists():
        raise RuntimeError("seed file not created")
    return seed


def case_registration_seed() -> bool:
    try:
        seed = run_register()
        data = json.loads(seed.read_text(encoding="utf-8"))
        if data.get("work_type") != "launch-environment repair":
            print("CASE registration-seed FAIL must")
            return False
        print("CASE registration-seed PASS must")
        return True
    except Exception:
        print("CASE registration-seed FAIL must")
        return False


def case_registration_idempotent() -> bool:
    try:
        seed1 = run_register()
        content1 = seed1.read_text(encoding="utf-8")
        seed2 = run_register()
        content2 = seed2.read_text(encoding="utf-8")
        if content1 != content2:
            print("CASE registration-idempotent FAIL must")
            return False
        print("CASE registration-idempotent PASS must")
        return True
    except Exception:
        print("CASE registration-idempotent FAIL must")
        return False


def case_presence_validates() -> bool:
    try:
        pres = json.loads(Path("presence.json").read_text(encoding="utf-8"))
        tool_name = pres.get("tool")
        if not tool_name or tool_name != "work-type-registration-env-repair":
            print("CASE presence-validates FAIL must")
            return False
        bt = find_bt()
        tool_dir = str(Path(".").absolute())
        result = subprocess.run(
            [sys.executable, str(bt), "validate", tool_dir, "--name", tool_name],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode != 0:
            print("CASE presence-validates FAIL must")
            return False
        if "presence tool" in result.stdout and "!=" in result.stdout:
            print("CASE presence-validates FAIL must")
            return False
        print("CASE presence-validates PASS must")
        return True
    except Exception:
        print("CASE presence-validates FAIL must")
        return False


def main():
    cases = [
        case_registration_seed,
        case_registration_idempotent,
        case_presence_validates,
    ]
    all_passed = all(case() for case in cases)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
