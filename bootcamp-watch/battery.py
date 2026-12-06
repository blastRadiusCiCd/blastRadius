#!/usr/bin/env python3
"""
Battery test for bootcamp-watch (CASE protocol).

Exercises the tool against a controlled set of test data that matches
the exact rejection pattern the tool is designed to catch: a synthetic
boot camp rejection is ingested into the backlog through the toolshop
CLI, the tool is invoked, and the battery asserts the tool filed a
break for the seeded rejection. A second case runs the tool against an
empty backlog state and asserts the quiet no-op path.
"""

import json
import os
import subprocess
import sys
import tempfile

SEED = {
    "kind": "gate-rejection",
    "gate": "bootcamp",
    "state": "parked",
    "id": "TEST-BC-20261205-001",
    "has_break": False,
    "created": "2026-12-05T00:10:00Z",
}

FAILURES = []


def case(name, ok, sev="must"):
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} {sev}")
    if sev == "must" and not ok:
        FAILURES.append(name)
    return ok


def seed_test_data() -> bool:
    """Insert the synthetic boot camp rejection that should be caught."""
    try:
        subprocess.run(
            ["toolshop", "backlog", "ingest", "--json", json.dumps(SEED)],
            check=True, capture_output=True, text=True,
        )
        print("bootcamp-watch battery: seeded test rejection")
        return True
    except Exception as e:  # pylint: disable=broad-except
        print(f"bootcamp-watch battery: seed failed — {e}", file=sys.stderr)
        return False


def run_tool(env_extra=None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["python3", "bootcamp_watch.py"],
        capture_output=True, text=True, check=False, env=env,
    )


def main() -> int:
    case("ingest-accepted", seed_test_data())

    result = run_tool()
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    case("watch-files-break",
         result.returncode == 0
         and f"filed break for job {SEED['id']}" in result.stdout)

    with tempfile.TemporaryDirectory() as empty_root:
        quiet = run_tool({"TOOLSHOP_STATE_ROOT": empty_root})
    case("empty-backlog-noop",
         quiet.returncode == 0
         and "no unhandled boot camp rejections" in quiet.stdout,
         sev="opt")

    if FAILURES:
        print(f"bootcamp-watch battery: FAIL — {', '.join(FAILURES)}",
              file=sys.stderr)
        return 1
    print("bootcamp-watch battery: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
