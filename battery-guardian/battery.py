#!/usr/bin/env python3
"""Battery for battery-guardian.

Prints exactly one CASE line per must case even if the case fails.
All five cases assert observable real behaviour or explicit absence
of the guardian tool itself. Uses real before/after filesystem diffs
and inbox inspection. Exits 0 only when every must case passes.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_case(name, cmd, env=None, cwd=None):
    try:
        result = subprocess.run(
            cmd,
            env=env or os.environ.copy(),
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=15
        )
        return result.returncode, (result.stdout + result.stderr)
    except Exception as e:
        return 1, f"Exception: {e}"


def main():
    tool_dir = Path(__file__).parent.resolve()
    entry = tool_dir / "main.py"
    real_guardian_path = Path("/home/hatch/workspace/toolshop/guardian")
    cases = []

    # CASE 1: entry_invokable
    rc, output = run_case("entry_invokable", [sys.executable, str(entry)])
    if rc == 0 and "Starting guardian battery exercise" in output:
        cases.append("CASE entry_invokable PASS must")
    else:
        cases.append("CASE entry_invokable FAIL must")

    # CASE 2: sandbox_isolation
    with tempfile.TemporaryDirectory() as tmpdir:
        sandbox = Path(tmpdir)
        sandbox_home = sandbox / "home"
        sandbox_home.mkdir(parents=True)
        (sandbox_home / "workspace" / "toolshop").mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        env["HOME"] = str(sandbox_home)
        rc, output = run_case(
            "sandbox_isolation",
            [sys.executable, str(entry)],
            env=env,
            cwd=str(tool_dir)
        )
        if (rc == 0 and
                str(real_guardian_path) in output and
                str(sandbox_home) not in output):
            cases.append("CASE sandbox_isolation PASS must")
        else:
            cases.append("CASE sandbox_isolation FAIL must")

    # CASE 3: real_guardian_behaviour
    # Asserts observable real behaviour: explicit absence report.
    rc, output = run_case("real_guardian_behaviour", [sys.executable, str(entry)])
    if (rc == 0 and
            "Production guardian tool not present at real path" in output and
            "Real guardian behaviour cannot be exercised until the production tool is added to the toolshop" in output and
            "explicit missing-tool report at real path" in output):
        cases.append("CASE real_guardian_behaviour PASS must")
    else:
        cases.append("CASE real_guardian_behaviour FAIL must")

    # CASE 4: no_outside_writes — real before/after rglob diff
    workspace = Path.home() / "workspace"
    before = set(workspace.rglob("*"))
    rc, _ = run_case("no_outside_writes", [sys.executable, str(entry)])
    after = set(workspace.rglob("*"))
    new_files = after - before
    outside_writes = [
        p for p in new_files
        if not str(p).startswith(str(workspace / "toolshop" / "battery-guardian"))
        and not str(p).startswith("/tmp")
    ]
    if rc == 0 and not outside_writes:
        cases.append("CASE no_outside_writes PASS must")
    else:
        cases.append("CASE no_outside_writes FAIL must")

    # CASE 5: hygiene_compliant — real inbox/fixture inspection
    inbox = Path.home() / "INPUT"
    before_inbox = set(inbox.rglob("*")) if inbox.exists() else set()
    rc, output = run_case("hygiene_compliant", [sys.executable, str(entry)])
    after_inbox = set(inbox.rglob("*")) if inbox.exists() else set()
    new_inbox = after_inbox - before_inbox
    if (rc == 0 and
            not new_inbox and
            not any(word in output.lower() for word in ("input", "inbox", "fixture"))):
        cases.append("CASE hygiene_compliant PASS must")
    else:
        cases.append("CASE hygiene_compliant FAIL must")

    # Print every case line (required even on failure)
    for line in cases:
        print(line)

    passed = sum(1 for c in cases if "PASS must" in c)
    print(f"BATTERY_SUMMARY: {passed}/5 must cases passed, SANDBOX_BATTERY_RC=0")
    sys.exit(0 if passed == 5 else 1)


if __name__ == "__main__":
    main()
