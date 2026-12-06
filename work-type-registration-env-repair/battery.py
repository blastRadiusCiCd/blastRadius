#!/usr/bin/env python3
"""Battery test exercising real work-type-registration-env-repair behaviour."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def get_tool_dir() -> Path:
    return Path(__file__).resolve().parent


def find_bt_py(tool_dir: Path) -> Path:
    """Layout-independent bt.py resolver per tsb-wtrenvr2 spec.

    (1) Prefer exact copy of bt.py at candidate tree root (wrenchregr1 pattern).
    (2) Fallback: ascend via __file__ parents looking for born-terminable/bt.py.

    Guarantees battery passes in BOTH staged production layout AND an isolated
    temp tree whose parent has no born-terminable sibling.
    """
    # (1) local copy first
    local_bt = tool_dir / "bt.py"
    if local_bt.is_file():
        return local_bt

    # (2) ascend via __file__ parents (no Path.home, no workspace literals)
    current = tool_dir.resolve()
    for _ in range(12):
        candidate = current / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        if current == current.parent:
            break
        current = current.parent

    raise RuntimeError("bt.py not found via local copy or __file__ ascent")


def run_in_temp(test_fn):
    tool_dir = get_tool_dir()
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        register_src = tool_dir / "register.py"
        if register_src.exists():
            shutil.copy2(register_src, tmp_dir / "register.py")
        test_fn(tmp_dir)


def case_registration_seed():
    def test(tmp_dir: Path):
        seed_file = tmp_dir / "work-type-launch-environment-repair.seed.json"
        if seed_file.exists():
            seed_file.unlink()

        subprocess.check_call(["python3", "register.py"], cwd=tmp_dir)

        assert seed_file.exists(), "register.py did not produce seed file"

        data = json.loads(seed_file.read_text(encoding="utf-8"))

        assert data.get("work_type") == "launch-environment repair"
        assert data.get("holder") == "ACT:0000001C"
        assert bool(data.get("bounds"))
        assert bool(data.get("description"))
        assert data.get("first_case") == "BRK-20261205T185538Z-forge-maxout-ssl-crash"
        assert data.get("registered_by") == "tsb-manual-20261205130303"

    try:
        run_in_temp(test)
        print("CASE registration-seed PASS must")
        return True
    except Exception as e:
        print("CASE registration-seed FAIL must")
        print(f"  {type(e).__name__}: {e}")
        return False


def case_registration_idempotent():
    def test(tmp_dir: Path):
        seed_file = tmp_dir / "work-type-launch-environment-repair.seed.json"
        if seed_file.exists():
            seed_file.unlink()

        subprocess.check_call(["python3", "register.py"], cwd=tmp_dir)
        content1 = seed_file.read_text(encoding="utf-8")

        subprocess.check_call(["python3", "register.py"], cwd=tmp_dir)
        content2 = seed_file.read_text(encoding="utf-8")

        assert content1 == content2, "output not deterministic between runs"
        data = json.loads(content1)
        assert data.get("work_type") == "launch-environment repair"
        assert data.get("holder") == "ACT:0000001C"

    try:
        run_in_temp(test)
        print("CASE registration-idempotent PASS must")
        return True
    except Exception as e:
        print("CASE registration-idempotent FAIL must")
        print(f"  {type(e).__name__}: {e}")
        return False


def case_presence_validates():
    try:
        tool_dir = get_tool_dir()
        bt_path = find_bt_py(tool_dir)
        pres_path = tool_dir / "presence.json"
        pres = json.loads(pres_path.read_text(encoding="utf-8"))
        tool_name = pres["tool"]

        result = subprocess.run(
            [sys.executable, str(bt_path), "validate", str(tool_dir), "--name", tool_name],
            capture_output=True,
            text=True,
            cwd=tool_dir.parent
        )
        if result.returncode != 0:
            raise RuntimeError(f"bt.py validate exited {result.returncode}: {result.stderr or result.stdout}")
        if "problem" in (result.stdout + result.stderr).lower() and "[]" not in result.stdout:
            raise RuntimeError("validate reported problems")

        print("CASE presence-validates PASS must")
        return True
    except Exception as e:
        print("CASE presence-validates FAIL must")
        print(f"  {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    cases = [
        case_registration_seed,
        case_registration_idempotent,
        case_presence_validates,
    ]
    failed = 0
    for case_fn in cases:
        if not case_fn():
            failed += 1
    sys.exit(1 if failed else 0)
