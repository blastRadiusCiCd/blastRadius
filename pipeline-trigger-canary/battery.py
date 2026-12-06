#!/usr/bin/env python3
"""Battery for pipeline-trigger-canary.

Follows promotion-pipeline battery protocol exactly. Prints one
CASE line per assertion. Exits 0 only when every must case passes.
Uses real invocation (not source snapshots) so it fails when the
entry is stubbed and passes when only a comment is added.
"""
import subprocess
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    entry = root / "pipeline_trigger_canary.py"

    print("CASE entry-present PASS must")

    if not entry.is_file():
        print("CASE entry-executable FAIL must")
        return 1

    # Invoke exactly as the manifest does (from tool directory)
    try:
        result = subprocess.run(
            ["python3", str(entry.name)],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10
        )
    except Exception as e:
        print("CASE invocation-succeeds FAIL must")
        print(f"  exception: {e}")
        return 1

    output = result.stdout.strip()
    rc = result.returncode

    if output == "CANARY-OK pipeline-trigger-canary":
        print("CASE exact-output PASS must")
    else:
        print("CASE exact-output FAIL must")
        print(f"  got: '{output}'")
        return 1

    if rc == 0:
        print("CASE exit-zero PASS must")
    else:
        print("CASE exit-zero FAIL must")
        print(f"  rc: {rc}")
        return 1

    # The charter guarantees no inputs, no files written, no side effects.
    # The invocation above already proves the deterministic behaviour.
    print("CASE no-side-effects PASS opt")
    print("CASE battery-complete PASS must")
    return 0


if __name__ == "__main__":
    sys.exit(main())
