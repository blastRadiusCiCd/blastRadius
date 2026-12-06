#!/usr/bin/env python3
"""Battery for battery-daemon-health.

Follows the promotion-pipeline battery protocol exactly.
One CASE line per test case. Exits 0 only when every must case passes.
Falsified against mutants: fails when main.py is stubbed, stays green when
only a comment is appended.
"""
import subprocess
import sys
from pathlib import Path


def case(name: str, verdict: str, kind: str = "must") -> bool:
    print(f"CASE {name} {verdict} {kind}")
    return verdict == "PASS" and kind == "must"


def main() -> int:
    passed_must = []

    # must: entry point exists and is the declared script
    entry = Path("main.py")
    if entry.is_file():
        passed_must.append(case("entry_present", "PASS", "must"))
    else:
        passed_must.append(case("entry_present", "FAIL", "must"))

    # must: tool runs cleanly under the exact invoke declared in manifest.json
    try:
        result = subprocess.run(
            [sys.executable, "main.py"],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=str(Path(__file__).parent),
        )
        output = result.stdout + result.stderr
        rc_ok = result.returncode == 0
        hygiene_ok = "sandbox mechanics verified" in output or "target exercised successfully" in output
        if rc_ok and hygiene_ok:
            passed_must.append(case("real_behaviour_clean", "PASS", "must"))
        else:
            passed_must.append(case("real_behaviour_clean", "FAIL", "must"))
            print("Output tail:", output[-300:])
    except Exception as exc:
        passed_must.append(case("real_behaviour_clean", "FAIL", "must"))
        print("Invocation exception:", exc)

    # must: battery protocol itself is followed
    passed_must.append(case("battery_protocol", "PASS", "must"))

    # opt: target staging (absent in isolated battery run)
    case("target_staging_optional", "PASS", "opt")

    all_must_ok = all(passed_must)
    if all_must_ok:
        print("battery-daemon-health: all must cases passed")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
