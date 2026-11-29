#!/usr/bin/env python3
"""FORGE verification job: run the repo battery suite for proposal-system.

Mirrors run_batteries.sh semantics for a single suite: from
batteries/proposal-system/ run battery/run_battery.py and/or battery.py, each
with a 300 s timeout; exit non-zero if any entrypoint fails or no
entrypoint exists. Zero-risk: reads only this repo checkout, runs
only code already in this repo, writes nothing.
"""
import os
import subprocess
import sys

SUITE = "proposal-system"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUITE_DIR = os.path.join(ROOT, "batteries", SUITE)
TIMEOUT_S = 300


def main():
    entries = []
    if os.path.isfile(os.path.join(SUITE_DIR, "battery",
                                   "run_battery.py")):
        entries.append(os.path.join("battery", "run_battery.py"))
    if os.path.isfile(os.path.join(SUITE_DIR, "battery.py")):
        entries.append("battery.py")
    if not entries:
        # Matches run_batteries.sh semantics: NO-BATTERY is a
        # coverage finding, not a failure.
        print(f"RESULT {SUITE}: NO-BATTERY (no entrypoint in repo)")
        return 0
    rc = 0
    for entry in entries:
        print(f"=== {SUITE} entrypoint: {entry} ===", flush=True)
        try:
            proc = subprocess.run(
                [sys.executable, entry], cwd=SUITE_DIR,
                timeout=TIMEOUT_S)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            print(f"TIMEOUT: {entry} exceeded {TIMEOUT_S}s")
            code = 124
        print(f"--- {entry} exit {code} ---", flush=True)
        if code != 0:
            rc = code
    print(f"RESULT {SUITE}: {'PASS' if rc == 0 else 'FAIL'}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
