
#!/usr/bin/env python3
"""
Battery test for bootcamp-watch (CASE protocol).

Exercises the tool against isolated TOOLSHOP_STATE_ROOT temp dirs.
All PASS lines are computed from real invocations of the entry point,
the resolved CLI, and bt.py validate. Follows promotion-pipeline
protocol exactly. No unconditional PASS.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


FAILURES = []


def case(name, ok, sev="must"):
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} {sev}")
    if sev == "must" and not ok:
        FAILURES.append(name)
    return ok


def _find_ancestor_with(marker: str) -> Path | None:
    """Walk up from __file__ until a directory containing the marker is found.
    Enables correct operation inside an isolated copy tree placed under a
    toolshop-shaped ancestor (the bcwatchr2 isolated-tree proof).
    """
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / marker).exists():
            if any(p == ".bt-tmp" or p.startswith("bt-cycle-") for p in current.parts):
                current = current.parent
                continue
            return current
        current = current.parent
    return None


def get_real_home() -> str:
    """Derive real HOME via ancestor search from toolshop root (parent.parent).
    Required for the real production break_filer (and bt.py) to resolve
    supporting paths under harness HOME=tempdir.
    """
    root = _find_ancestor_with("bin/toolshop")
    if root is None:
        root = _find_ancestor_with("born-terminable/bt.py")
    if root is not None:
        return str(root.parent.parent.resolve())
    print("battery: error: unable to derive real HOME via ancestor search", file=sys.stderr)
    sys.exit(1)


def get_toolshop_cli():
    root = _find_ancestor_with("bin/toolshop")
    if root is not None:
        cli_path = root / "bin" / "toolshop"
        if cli_path.is_file():
            return [sys.executable, str(cli_path)]
    which = shutil.which("toolshop")
    if which:
        return [which]
    return None


def get_bt_py():
    root = _find_ancestor_with("born-terminable/bt.py")
    if root is not None:
        bt_path = root / "born-terminable" / "bt.py"
        if bt_path.is_file():
            return bt_path
    return None


def main() -> int:
    tool_dir = Path(__file__).parent
    seed = {
        "kind": "gate-rejection",
        "gate": "bootcamp",
        "state": "parked",
        "id": "TEST-BC-20261205-001",
        "has_break": False,
        "created": "2026-12-06T14:00:00Z",
    }

    # ingest + watch in same isolated state root
    with tempfile.TemporaryDirectory() as td:
        state_root = Path(td)
        env = dict(os.environ)
        env["TOOLSHOP_STATE_ROOT"] = str(state_root)
        env["HOME"] = get_real_home()
        cli = get_toolshop_cli()
        ingest_ok = False
        if cli:
            try:
                cmd = cli + ["backlog", "ingest", "--json", json.dumps(seed)]
                subprocess.run(
                    cmd,
                    check=True,
                    capture_output=True,
                    env=env,
                )
                ingest_ok = True
            except Exception:
                pass
        case("ingest-accepted", ingest_ok, "must")

        watch_ok = False
        if ingest_ok:
            result = subprocess.run(
                ["python3", "bootcamp_watch.py"],
                cwd=tool_dir,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            filed_text = "filed break for job TEST-BC-20261205-001"
            watch_ok = (
                result.returncode == 0
                and filed_text in result.stdout
            )
            if not watch_ok and result.stdout:
                print("Watch stdout:", result.stdout.strip())
            if result.stderr:
                print("Watch stderr:", result.stderr.strip(), file=sys.stderr)
        case("watch-files-break", watch_ok, "must")

    # empty state root case
    with tempfile.TemporaryDirectory() as td2:
        env = dict(os.environ)
        env["TOOLSHOP_STATE_ROOT"] = str(td2)
        env["HOME"] = get_real_home()
        quiet = subprocess.run(
            ["python3", "bootcamp_watch.py"],
            cwd=tool_dir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        noop_ok = (
            quiet.returncode == 0
            and "no unhandled boot camp rejections found" in quiet.stdout
        )
        case("empty-backlog-noop", noop_ok, "must")

    # bt.py validate on tree staged as bootcamp-watch
    bt = get_bt_py()
    validate_ok = False
    if bt:
        try:
            with tempfile.TemporaryDirectory() as td:
                staging = Path(td) / "bootcamp-watch"
                shutil.copytree(tool_dir, staging)
                env = dict(os.environ)
                env["HOME"] = get_real_home()
                vresult = subprocess.run(
                    [sys.executable, str(bt), "validate", str(staging)],
                    capture_output=True,
                    text=True,
                    check=False,
                    env=env,
                )
                validate_ok = vresult.returncode == 0
        except Exception:
            validate_ok = False
    case("bt-validate-clean", validate_ok, "must")

    if FAILURES:
        print(f"battery: FAIL — {', '.join(FAILURES)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
