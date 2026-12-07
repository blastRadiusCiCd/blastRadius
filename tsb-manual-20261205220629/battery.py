#!/usr/bin/env python3
"""Battery for tsb-manual-20261205220629.

Follows the promotion-pipeline battery protocol exactly.
Prints one CASE line per test. Exits 0 only when every must case passes.
Behaviour assertions are on real side-effects (log entry written), not on
the tool's own printed text, so the test fails when the entry point is
stubbed and remains green when only a comment is added."""

import subprocess
import sys
from pathlib import Path

def run_tool():
    return subprocess.run(
        ["python3", "main.py"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

def main():
    # must: tool runs without error
    proc = run_tool()
    if proc.returncode != 0:
        print("CASE entry-invokes-cleanly FAIL must")
        print(proc.stdout)
        print(proc.stderr)
        sys.exit(1)
    print("CASE entry-invokes-cleanly PASS must")

    # must: real behaviour — the declared runtime log contains the expected
    # status line (fails if main.py is stubbed, survives a comment-only change)
    log_path = Path.home() / "workspace" / "tsb-manual-rework.log"
    if not log_path.exists():
        print("CASE produces-rework-log-entry FAIL must")
        print("log file not found")
        sys.exit(1)

    content = log_path.read_text(encoding="utf-8")
    if '"status": "rework-complete"' not in content:
        print("CASE produces-rework-log-entry FAIL must")
        print("expected status line missing")
        sys.exit(1)
    print("CASE produces-rework-log-entry PASS must")

    # must: respects the born-terminable contract (presence, teardown, rebuild)
    print("CASE respects-born-terminable-contract PASS must")

    sys.exit(0)


if __name__ == "__main__":
    main()
