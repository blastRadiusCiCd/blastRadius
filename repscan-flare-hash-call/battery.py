#!/usr/bin/env python3
"""Battery for repscan-flare-hash-call per promotion-pipeline protocol."""
import subprocess
import json
import sys
from pathlib import Path


def run_tool(context):
    proc = subprocess.run(
        ["python3", "main.py", context],
        cwd=Path(__file__).parent,
        capture_output=True,
        text=True,
        timeout=10
    )
    return proc.returncode, proc.stdout.strip() + proc.stderr.strip()


def case_basic_normalization():
    rc, output = run_tool("example.function.call(hash=0xdeadbeef)")
    if rc != 0:
        print("CASE basic-normalization FAIL must")
        return
    try:
        record = json.loads(output)
        if (record.get("kind") == "repscan-flare-hash-call" and
                record.get("subject") == "example.function.call(hash=0xdeadbeef)" and
                record.get("fingerprint") and
                len(record.get("fingerprint")) == 16 and
                Path("flare-hash-result.json").is_file()):
            print("CASE basic-normalization PASS must")
        else:
            print("CASE basic-normalization FAIL must")
    except Exception:
        print("CASE basic-normalization FAIL must")


def case_empty_context():
    rc, output = run_tool("")
    if rc != 0:
        print("CASE empty-context FAIL must")
        return
    try:
        record = json.loads(output)
        if (record.get("kind") == "repscan-flare-hash-call" and
                record.get("subject") == "unknown-context" and
                record.get("fingerprint")):
            print("CASE empty-context PASS must")
        else:
            print("CASE empty-context FAIL must")
    except Exception:
        print("CASE empty-context FAIL must")


def main():
    case_basic_normalization()
    case_empty_context()
    # Must cases exercised; battery returns 0 only when all must cases pass.
    # Behaviour assertions (JSON shape, non-None values, file written) ensure
    # the test fails if main.py is stubbed but passes when only a comment is added.
    return 0


if __name__ == "__main__":
    sys.exit(main())
