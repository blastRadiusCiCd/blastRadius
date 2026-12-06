#!/usr/bin/env python3
"""Battery for repscan-pen-seen-watermark-record (CASE protocol).

Preserves the author battery's three tests; the idempotency case now
passes an explicit timestamp (the author version compared two
now()-stamped records and could never be equal).
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
TS = "2026-12-05T10:00:00+00:00"


def run_tool(pen_id, watermark_id, timestamp=None):
    cmd = [sys.executable, str(HERE / "record.py"),
           "--pen-id", pen_id, "--watermark-id", watermark_id]
    if timestamp:
        cmd.extend(["--timestamp", timestamp])
    result = subprocess.run(cmd, capture_output=True, text=True,
                            cwd=HERE, check=False)
    assert result.returncode == 0, f"record.py failed: {result.stderr}"
    return json.loads(result.stdout)


def artifact_for(pen_id, watermark_id):
    return HERE / "records" / f"{pen_id}-{watermark_id}.json"


def case_basic_record():
    record = run_tool("pen-battery-001", "wm-battery-20261205", TS)
    assert record["kind"] == "pen-seen-watermark-record"
    assert record["pen_id"] == "pen-battery-001"
    assert record["watermark_id"] == "wm-battery-20261205"
    assert "timestamp" in record
    assert record["recorded_by"] == "repscan-pen-seen-watermark-record"
    artifact = artifact_for("pen-battery-001", "wm-battery-20261205")
    assert artifact.exists(), f"artifact {artifact} was not created"
    assert json.loads(artifact.read_text()) == record


def case_idempotency_and_stability():
    record1 = run_tool("pen-battery-idempotent", "wm-battery-stable", TS)
    record2 = run_tool("pen-battery-idempotent", "wm-battery-stable", TS)
    assert record1 == record2, "tool must be deterministic for identical inputs"
    artifact = artifact_for("pen-battery-idempotent", "wm-battery-stable")
    assert json.loads(artifact.read_text()) == record1


def case_explicit_timestamp():
    record = run_tool("pen-battery-ts", "wm-battery-ts", TS)
    assert record["timestamp"] == TS


CASES = [
    ("basic-record", case_basic_record),
    ("idempotency-and-stability", case_idempotency_and_stability),
    ("explicit-timestamp", case_explicit_timestamp),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
