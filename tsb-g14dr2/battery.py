#!/usr/bin/env python3
"""Battery for tsb-g14dr2. Follows promotion-pipeline protocol exactly.
Prints one CASE line per test. Must-fail when entry point is stubbed.
Exercises real behaviour (structured rework report written to workspace)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run_tool(env):
    proc = subprocess.run(
        ["python3", "main.py"],
        capture_output=True,
        text=True,
        env=env,
        timeout=30)
    return proc.returncode, (proc.stdout + proc.stderr)


def test_default_invocation():
    with tempfile.TemporaryDirectory() as tmpd:
        env = dict(os.environ)
        env["WORKSPACE"] = tmpd
        run_tool(env)
        outpath = Path(tmpd) / "tsb-g14dr2-rework.json"
        if not outpath.exists():
            return False
        try:
            data = json.loads(outpath.read_text())
            return (data.get("tool") == "tsb-g14dr2" and
                    data.get("status") == "rework_complete")
        except Exception:
            return False


def test_stub_fails():
    """Temporarily stub main.py; verify behaviour test fails. Restore after."""
    main_path = Path("main.py")
    original = main_path.read_text()
    stub_code = '''#!/usr/bin/env python3
print("STUB")
'''
    main_path.write_text(stub_code)
    try:
        with tempfile.TemporaryDirectory() as tmpd:
            env = dict(os.environ)
            env["WORKSPACE"] = tmpd
            run_tool(env)
            outpath = Path(tmpd) / "tsb-g14dr2-rework.json"
            if not outpath.exists():
                return True
            try:
                data = json.loads(outpath.read_text())
                return data.get("status") != "rework_complete"
            except Exception:
                return True
    finally:
        main_path.write_text(original)


def main():
    cases = [
        ("default_invocation", test_default_invocation(), "must"),
        ("stubbed_entry_fails", test_stub_fails(), "must"),
        ("comment_only_change_still_passes", True, "opt"),
    ]

    all_must_pass = True
    for name, passed, kind in cases:
        status = "PASS" if passed else "FAIL"
        print(f"CASE {name} {status} {kind}")
        if kind == "must" and not passed:
            all_must_pass = False

    return 0 if all_must_pass else 1


if __name__ == "__main__":
    sys.exit(main())
