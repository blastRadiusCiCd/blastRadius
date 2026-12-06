#!/usr/bin/env python3
"""Battery for maintenance-fix-4-envfill-failclosed.

Follows the promotion pipeline battery protocol: one CASE line per
test, exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only when
every must case passes. Assertions are against real tool invocations
so the battery fails if main.py is stubbed and remains green when
only a comment is appended.
"""
import subprocess
import sys
from pathlib import Path


def run_tool(command: str, env_prefix: str = "") -> tuple[str, int]:
    """Run the tool exactly as the manifest invoke line does."""
    args = [sys.executable, "main.py", command]
    if env_prefix:
        args.extend(["--env", env_prefix])
    proc = subprocess.run(
        args,
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
        timeout=10,
    )
    return proc.stdout.strip(), proc.returncode


def main() -> None:
    cases = [
        ("simple-echo", "echo hello", "FOO=bar", "FOO=bar echo hello", 0, "must"),
        ("compound-and", "echo hello && echo world", "FOO=bar",
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("compound-pipe", "cat file | grep pat", "", 
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("compound-semicolon", "echo one; echo two", "", 
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("redirection", "echo hi > /tmp/out.txt", "", 
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("backticks", "echo `date`", "", 
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("subshell", "echo $(date)", "", 
         "REFUSE: contains shell operators - route to evaluator", 1, "must"),
        ("simple-no-env", "ls -l", "", "ls -l", 0, "must"),
        ("env-with-spaces", "echo hello", "A='one two' B=three", 
         "A='one two' B=three echo hello", 0, "opt"),
    ]

    all_must_pass = True
    for name, cmd, envp, expected_out, expected_rc, kind in cases:
        out, rc = run_tool(cmd, envp)
        if expected_out in out and rc == expected_rc:
            print(f"CASE {name} PASS {kind}")
        else:
            print(f"CASE {name} FAIL {kind}")
            print(f"  got: {out!r} rc={rc} (expected {expected_out!r} rc={expected_rc})")
            if kind == "must":
                all_must_pass = False

    sys.exit(0 if all_must_pass else 1)


if __name__ == "__main__":
    main()
