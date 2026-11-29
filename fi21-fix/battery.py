#!/usr/bin/env python3
"""Pipeline battery protocol adapter.

Runs the tool's case battery (battery_cases.py: the author battery with
its cases and assertions unchanged) and re-emits each case result in
the pipeline protocol: CASE <name> PASS|FAIL must. Exits 0 only if the
case battery itself exits 0, at least one case ran, and no case failed.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
CASE_LINE = re.compile(r"^(PASS|FAIL)\s+(\S+)")


def main() -> int:
    proc = subprocess.run(
        [sys.executable, str(HERE / "battery_cases.py")],
        cwd=str(HERE), capture_output=True, text=True)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    results = {}
    for line in proc.stdout.splitlines():
        m = CASE_LINE.match(line.strip())
        if m:
            name = m.group(2).rstrip(":")
            if results.get(name) != "FAIL":
                results[name] = m.group(1)
    for name, res in results.items():
        print(f"CASE {name} {res} must")
    if proc.returncode != 0 or not results or "FAIL" in results.values():
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
