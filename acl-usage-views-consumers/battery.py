#!/usr/bin/env python3
"""Battery for acl-usage-views-consumers tool.

Follows promotion pipeline battery protocol exactly. Uses real
invocations of the entry point. Passes when only a comment is added
to the entry point; fails when the entry point is stubbed (no output,
wrong return code, missing side-effects)."""

import subprocess
import sys
from pathlib import Path


def run_tool():
    """Run exactly as the manifest declares."""
    cwd = Path(__file__).parent
    result = subprocess.run(
        ["python3", "acl_usage_views_consumers.py"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=10
    )
    return result


def main():
    result = run_tool()
    stdout = result.stdout
    log_path = Path("migration.log")

    cases = []

    # Must cases exercise real behaviour
    invokes_cleanly = result.returncode == 0 and "Migration completed" in stdout
    cases.append(("invokes_cleanly", invokes_cleanly, "must"))

    consumer_count = stdout.count("  * ")
    cases.append(("processes_exactly_8_consumers", invokes_cleanly and consumer_count == 8, "must"))

    log_written = log_path.exists() and log_path.stat().st_size > 100
    cases.append(("writes_migration_log", invokes_cleanly and log_written, "must"))

    has_acl_terminology = "ACL lens views" in stdout and "ACL-USAGE" in stdout
    cases.append(("uses_acl_lens_terminology", invokes_cleanly and has_acl_terminology, "must"))

    # Optional case
    log_content_ok = (log_written and
                      "weights updater" in log_path.read_text(encoding="utf-8") and
                      "feed-sentinel state" in log_path.read_text(encoding="utf-8"))
    cases.append(("log_contains_all_consumers", log_content_ok, "opt"))

    all_must_pass = all(passed for _, passed, typ in cases if typ == "must")

    for name, passed, typ in cases:
        status = "PASS" if passed else "FAIL"
        print(f"CASE {name} {status} {typ}")

    sys.exit(0 if all_must_pass else 1)


if __name__ == "__main__":
    main()
