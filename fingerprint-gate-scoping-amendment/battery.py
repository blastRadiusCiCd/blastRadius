#!/usr/bin/env python3
"""Battery for fingerprint-gate-scoping-amendment.

Exercises the scoped gate in both directions plus fail-closed case.
Follows promotion-pipeline battery protocol exactly.
"""
import json
import subprocess
import sys
from pathlib import Path


def run_case(name, bound_class, has_hits, expected_verdict, kind="must"):
    candidate = {
        "bound_class": bound_class,
        "fingerprint_hits": has_hits,
        "test_case": name
    }

    proc = subprocess.run(
        ["python3", "scoper.py"],
        input=json.dumps(candidate),
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent
    )

    try:
        result = json.loads(proc.stdout)
        actual = result.get("verdict")
        success = (actual == expected_verdict)
        status = "PASS" if success else "FAIL"
        print(f"CASE {name} {status} {kind}")
        if not success:
            print(f"  expected={expected_verdict} actual={actual}")
    except Exception as e:
        print(f"CASE {name} FAIL {kind}")
        print(f"  parse error: {e}")
        success = False

    return success


def main():
    cases = [
        ("phone-internal-with-hits", "phone-side-internal", True, "PASS", "must"),
        ("work-bound-with-hits", "work-bound", True, "REJECT", "must"),
        ("phone-internal-clean", "phone-side-internal", False, "PASS", "must"),
        ("work-bound-clean", "work-bound", False, "PASS", "must"),
        ("undeclared-treated-as-work-bound", None, True, "REJECT", "must"),
        ("unknown-bound-treated-as-work-bound", "unknown", True, "REJECT", "must"),
    ]

    all_must_passed = True
    for name, bound, hits, expected, kind in cases:
        if not run_case(name, bound, hits, expected, kind):
            if kind == "must":
                all_must_passed = False

    # Mutant test: if scoper were stubbed to always PASS, the REJECT
    # cases above would have failed the battery.
    if all_must_passed:
        sys.exit(0)
    sys.exit(1)


if __name__ == "__main__":
    main()
