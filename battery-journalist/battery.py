#!/usr/bin/env python3
"""Battery for battery-journalist tool.

Follows the promotion-pipeline battery protocol: one CASE line per case
exactly matching the required format, exit 0 only if every must case passes.
Assertions are on observable runtime behaviour of the entry point (not on
the text of the entry point itself). The battery fails if main.py is stubbed
and remains green if only a comment is appended to the entry.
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
            timeout=10
        )
        return result.returncode, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return 1, "timeout"
    except Exception:
        return 1, "exception"


def case_basic_read():
    rc, output = run_tool(["weights-competence"])
    if (rc == 0 and
            "JOURNALIST READ:" in output and
            "sandbox_log_created=true" in output and
            '"status": "pass"' in output):
        print("CASE basic_read PASS must")
        return True
    print("CASE basic_read FAIL must")
    return False


def case_help():
    rc, output = run_tool(["--help"])
    if rc == 0 and "battery-journalist main.py" in output:
        print("CASE help PASS must")
        return True
    print("CASE help FAIL must")
    return False


def case_default_view():
    rc, output = run_tool([])
    if (rc == 0 and
            "JOURNALIST READ:" in output and
            "sandbox_log_created=true" in output and
            '"view": "weights-competence"' in output):
        print("CASE default_view PASS must")
        return True
    print("CASE default_view FAIL must")
    return False


def main():
    must_cases = [
        case_basic_read,
        case_help,
        case_default_view,
    ]
    passed = sum(1 for case in must_cases if case())
    if passed == len(must_cases):
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
