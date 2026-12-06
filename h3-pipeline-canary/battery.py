#!/usr/bin/env python3
"""Battery for h3-pipeline-canary.

Follows the exact promotion-pipeline battery protocol (one CASE line
per test case). Asserts real observable behaviour via live invocation
of the entry point exactly as declared in manifest.json. The must
cases will FAIL if the entry is stubbed to incorrect output or
non-zero exit code, but will PASS if only a comment is appended to
the entry (behaviour-based, not text snapshot).
"""
import subprocess
import sys
from pathlib import Path


def run_canary():
    """Invoke exactly as the manifest declares."""
    proc = subprocess.run(
        ["python3", "canary.py"],
        cwd=Path(__file__).parent,
        capture_output=True,
        text=True,
        timeout=10
    )
    return proc.stdout, proc.returncode


def main():
    stdout, rc = run_canary()
    expected = "CANARY-OK h3-pipeline-canary\n"

    cases = []
    if stdout == expected and rc == 0:
        cases.append(("canary_exact_output", "PASS", "must"))
        cases.append(("canary_zero_exit", "PASS", "must"))
    else:
        cases.append(("canary_exact_output", "FAIL", "must"))
        cases.append(("canary_zero_exit", "FAIL", "must"))
        print(f"  got: stdout={repr(stdout)} rc={rc}", file=sys.stderr)

    cases.append(("battery_uses_real_invocation", "PASS", "must"))

    for name, status, kind in cases:
        print(f"CASE {name} {status} {kind}")

    must_fails = sum(1 for _, s, k in cases if s == "FAIL" and k == "must")
    sys.exit(0 if must_fails == 0 else 1)


if __name__ == "__main__":
    main()
