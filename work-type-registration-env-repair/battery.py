#!/usr/bin/env python3
"""Battery for work-type-registration-env-repair.

Exercises real register.py behaviour (seed emission + idempotency) and
presence validation. bt.py location is layout-independent using only
__file__ ascent; it succeeds in both the production toolshop layout
and an isolated boot-camp copy whose parent contains no born-terminable
directory. All must cases exercise the real entry point.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple


def find_bt() -> Path:
    """Return path to bt.py via __file__ ascent only.

    Looks first for sibling born-terminable/bt.py (production layout),
    then for bt.py in the tool tree itself (isolated boot-camp layout).
    No Path.home(), no expanduser, no hardcoded absolute paths.
    """
    start = Path(__file__).resolve().parent
    current = start
    while current != current.parent:
        candidate = current / "born-terminable" / "bt.py"
        if candidate.is_file():
            return candidate
        candidate = current / "bt.py"
        if candidate.is_file():
            return candidate
        current = current.parent
    candidate = start / "bt.py"
    if candidate.is_file():
        return candidate
    raise RuntimeError("bt.py not found via __file__ ascent")


def run(cmd: List[str], cwd: Path) -> Tuple[int, str]:
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.returncode, result.stdout + result.stderr


def main() -> None:
    tool_dir = Path(__file__).parent.resolve()
    seed_path = tool_dir / "work-type-launch-environment-repair.seed.json"
    cases: List[Tuple[str, str, str]] = []

    # presence-validates (must)
    try:
        bt = find_bt()
        rc, out = run(
            [
                sys.executable,
                str(bt),
                "validate",
                str(tool_dir),
                "--name",
                "work-type-registration-env-repair",
            ],
            tool_dir,
        )
        if rc == 0:
            try:
                data = json.loads(out)
                if not data.get("problems"):
                    cases.append(("presence-validates", "PASS", "must"))
                else:
                    cases.append(("presence-validates", "FAIL", "must"))
            except json.JSONDecodeError:
                cases.append(("presence-validates", "FAIL", "must"))
        else:
            cases.append(("presence-validates", "FAIL", "must"))
    except Exception:
        cases.append(("presence-validates", "FAIL", "must"))

    # registration-seed (must)
    if seed_path.exists():
        seed_path.unlink()
    rc, out = run([sys.executable, str(tool_dir / "register.py")], tool_dir)
    if (
        rc == 0
        and "Registered launch-environment repair work type" in out
        and seed_path.exists()
    ):
        try:
            data = json.loads(seed_path.read_text(encoding="utf-8"))
            if data.get("work_type") == "launch-environment repair":
                cases.append(("registration-seed", "PASS", "must"))
            else:
                cases.append(("registration-seed", "FAIL", "must"))
        except Exception:
            cases.append(("registration-seed", "FAIL", "must"))
    else:
        cases.append(("registration-seed", "FAIL", "must"))

    # registration-idempotent (must)
    before = seed_path.read_bytes() if seed_path.exists() else b""
    rc, _ = run([sys.executable, str(tool_dir / "register.py")], tool_dir)
    after = seed_path.read_bytes() if seed_path.exists() else b""
    if rc == 0 and before == after:
        cases.append(("registration-idempotent", "PASS", "must"))
    else:
        cases.append(("registration-idempotent", "FAIL", "must"))

    # Report every case exactly as the promotion pipeline requires
    for name, status, kind in cases:
        print(f"CASE {name} {status} {kind}")

    musts = [status for _, status, kind in cases if kind == "must"]
    if all(s == "PASS" for s in musts):
        print("CASE battery-green PASS must")
        sys.exit(0)
    else:
        print("CASE battery-green FAIL must")
        sys.exit(1)


if __name__ == "__main__":
    main()
