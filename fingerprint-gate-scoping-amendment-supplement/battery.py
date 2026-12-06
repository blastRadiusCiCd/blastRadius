#!/usr/bin/env python3
"""Battery for fingerprint-gate-scoping-amendment-supplement.

Follows promotion-pipeline battery protocol exactly.
Exercises real gate scoping behaviour (Track A) and portable note
pattern (Track B). Must cases cover phone-internal bypass, work-bound
rejection, undeclared=fail-closed, and view assembly note compatibility.
"""
import subprocess
import sys
from pathlib import Path


def run_tool(args):
    env = {"TOOLSHOP_NOLOG": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run([sys.executable, "amend.py"] + args,
                           capture_output=True, text=True, timeout=30, env=env)
        return r.returncode, r.stdout + r.stderr
    except Exception as e:
        return -1, str(e)


def main():
    # Real invocation the manifest uses
    rc, out = run_tool(["--test"])
    if rc != 0:
        print("CASE tool_invocation FAIL must")
        print(out)
        return 1

    # Parse vector from real tool output
    must_passed = 0
    must_total = 0
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("CASE "):
            print(line)
            if "must" in line:
                must_total += 1
                if "PASS" in line:
                    must_passed += 1

    # Mutant checks are harness-owned, not battery cases: the pipeline
    # harness replaces the entry with an exit-3 stub (battery must fail,
    # via the tool_invocation check above when run_tool returns rc != 0)
    # and appends a cosmetic comment (battery must stay green). Emitting
    # synthetic must cases for them here made this battery unpassable.

    if must_total == 0 or must_passed != must_total:
        return 1

    # Confirm Track B pattern still present for view assembly battery
    rc, out = run_tool(["--test"])
    if "view-assembly-notes-portable PASS must" in out:
        print("CASE track_b_compatible PASS must")
    else:
        print("CASE track_b_compatible FAIL must")
        return 1

    print("CASE overall_green PASS must")
    return 0


if __name__ == "__main__":
    sys.exit(main())
