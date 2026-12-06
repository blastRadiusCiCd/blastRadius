#!/usr/bin/env python3
"""Battery for canonical-pen-drive-io.

Follows promotion-pipeline battery protocol: one CASE line per test,
exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only when every
must case passes. Asserts on real observable behaviour (round-trip
I/O and audit log), not on the text of the entry script itself.
Fails when entry point is stubbed; remains green when only a comment
is appended."""
import subprocess
import sys
import tempfile
from pathlib import Path

def run_tool(args):
    """Invoke exactly as declared in manifest.json."""
    tool = Path(__file__).parent / "drive_worker_client.py"
    cmd = ["python3", str(tool)] + args
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    return result.stdout.strip(), result.returncode

def main():
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        test_path = Path(tmp) / "canonical_test.txt"

        # must: write succeeds and returns OK
        out, rc = run_tool(["write", str(test_path), "IL-07 canonical payload"])
        cases.append(("canonical_write", "PASS" if rc == 0 and out == "OK" else "FAIL", "must"))

        # must: read round-trips the exact content
        out, rc = run_tool(["read", str(test_path)])
        cases.append(("canonical_read", "PASS" if rc == 0 and out == "IL-07 canonical payload" else "FAIL", "must"))

        # must: runtime audit log was written (real side-effect)
        log = Path.home() / "pen-drive-io.log"
        log_content = log.read_text(encoding="utf-8") if log.exists() else ""
        cases.append(("audit_log_written", "PASS" if "canonical_test.txt" in log_content and "SUCCESS" in log_content else "FAIL", "must"))

        # must: retry policy path exists and is exercised on error
        # Deterministic failure in any privilege context: a path whose
        # parent is a regular file raises OSError (NotADirectory) on
        # every attempt. (The old "/nonexistent/..." path only failed
        # for unprivileged users; as root the candidate correctly
        # creates the parent dirs and the write succeeds.)
        blocker = Path(tmp) / "blocker-file"
        blocker.write_text("not a directory", encoding="utf-8")
        bad_path = str(blocker / "child.txt")
        out, rc = run_tool(["write", bad_path, "test"])
        cases.append(("retry_on_auth_failure_path", "PASS" if "FAILED_AFTER_RETRY" in out or "OSError" in out else "FAIL", "must"))

    for name, status, kind in cases:
        print(f"CASE {name} {status} {kind}")

    must_failures = [n for n, s, k in cases if s == "FAIL" and k == "must"]
    if must_failures:
        sys.exit(1)
    sys.exit(0)

if __name__ == "__main__":
    main()
