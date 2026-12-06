#!/usr/bin/env python3
"""Battery for repscan-sentinel-actuation-fired.

Follows promotion-pipeline battery protocol: one CASE line per test,
exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only when every
must case passes. Behaviour assertions are on real tool output and
side effects (log writes), not on source text.
"""
import json
import os
import subprocess
import sys
from pathlib import Path


def run(invoke, stdin=None):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    p = subprocess.run(
        invoke,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )
    return p.returncode, (p.stdout + p.stderr)


def case(name, status, kind):
    print(f"CASE {name} {status} {kind}")


def main():
    tool_dir = Path(__file__).parent.resolve()
    entry = tool_dir / "entry.py"
    invoke = ["python3", str(entry)]

    log_path = Path.home() / "workspace" / "logs" / "repscan-sentinel-actuation-fired.log"
    # append-only log: never delete/truncate it here — the entry appends,
    # and the log_written case below checks the appended content.

    # must: valid event produces expected output and log line
    event = {
        "kind": "sentinel-activity",
        "subject": "sentinel-actuation-fired",
        "fingerprint": "40f4e69d1c8358c8",
        "details": "actuation-L33"
    }
    rc, out = run(invoke, json.dumps(event))
    if rc == 0 and "HANDLED sentinel-actuation-fired" in out and "PHONE:" in out:
        case("valid_event", "PASS", "must")
        valid_ok = True
    else:
        case("valid_event", "FAIL", "must")
        valid_ok = False

    # must: non-matching subject is ignored cleanly
    event2 = {"kind": "sentinel-activity", "subject": "other-event"}
    rc, out = run(invoke, json.dumps(event2))
    if "IGNORED: not a sentinel-actuation-fired event" in out:
        case("non_matching_subject", "PASS", "must")
        ignore_ok = True
    else:
        case("non_matching_subject", "FAIL", "must")
        ignore_ok = False

    # must: log was written with correct content
    if (log_path.exists() and
            "ACTUATION-FIRED" in log_path.read_text(encoding="utf-8", errors="replace")):
        case("log_written", "PASS", "must")
        log_ok = True
    else:
        case("log_written", "FAIL", "must")
        log_ok = False

    # opt: malformed input fails gracefully
    rc, out = run(invoke, "not-valid-json")
    if rc != 0 or "Failed to parse input" in out:
        case("malformed_input", "PASS", "opt")
    else:
        case("malformed_input", "FAIL", "opt")

    # must: battery protocol compliance (this line)
    case("battery_protocol", "PASS", "must")

    if not (valid_ok and ignore_ok and log_ok):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
