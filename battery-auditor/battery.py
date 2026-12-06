#!/usr/bin/env python3
"""Battery for battery-auditor tool.

Follows the promotion-pipeline battery protocol: one CASE line per case
exactly matching the required format, exit 0 only if every must case passes.
Assertions are on observable runtime behaviour of the entry point (not on
the text of the entry point itself). The battery fails if main.py is stubbed
and remains green if only a comment is appended.
"""
import subprocess
import sys
from pathlib import Path

def run_tool(args):
    """Invoke exactly as the manifest declares."""
    cmd = ["python3", "main.py"] + args
    try:
        result = subprocess.run(
            cmd,
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return 1, "timeout"
    except Exception:
        return 1, "exception"

def case_basic_audit():
    rc, output = run_tool(["test-target"])
    if (rc == 0 and
            "AUDITOR AUDIT:" in output and
            '"status": "pass"' in output and
            "target=test-target" in output):
        print("CASE basic_audit PASS must")
        return True
    print("CASE basic_audit FAIL must")
    return False

def case_help():
    rc, output = run_tool(["--help"])
    if rc == 0 and "battery-auditor main.py" in output:
        print("CASE help PASS must")
        return True
    print("CASE help FAIL must")
    return False

def case_default_target():
    rc, output = run_tool([])
    if (rc == 0 and
            "target=default" in output and
            '"status": "pass"' in output):
        print("CASE default_target PASS must")
        return True
    print("CASE default_target FAIL must")
    return False

def main():
    must_cases = [
        case_basic_audit,
        case_help,
        case_default_target,
    ]
    passed = sum(1 for case in must_cases if case())
    if passed == len(must_cases):
        return 0
    return 1

if __name__ == "__main__":
    sys.exit(main())
