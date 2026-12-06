#!/usr/bin/env python3
"""Battery for repscan-bus-seat-idle (CASE protocol)."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def run_case(payload):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_path = tmp / "input.json"
        out_path = tmp / "output.json"
        in_path.write_text(json.dumps(payload), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(HERE / "main.py"),
             "--input", str(in_path), "--output", str(out_path)],
            capture_output=True, text=True, check=False)
        assert result.returncode == 0, f"main failed: {result.stderr}"
        return json.loads(out_path.read_text(encoding="utf-8"))


def check(payload, expected_alert):
    report = run_case(payload)
    assert report["alert_level"] == expected_alert, \
        f"expected {expected_alert}, got {report['alert_level']}"
    assert report["processed_by"] == "repscan-bus-seat-idle"
    assert "recommendation" in report


def case_short_idle():
    check({"seat_id": "BUS-A-012", "status": "idle",
           "timestamp": "2026-12-05T10:15:00Z", "idle_duration_minutes": 7}, "low")


def case_medium_idle():
    check({"seat_id": "BUS-C-045", "status": "idle",
           "timestamp": "2026-12-05T14:22:00Z", "idle_duration_minutes": 22}, "medium")


def case_long_idle():
    check({"seat_id": "BUS-F-078", "status": "idle",
           "timestamp": "2026-12-05T16:40:00Z", "idle_duration_minutes": 67}, "high")


def case_non_idle():
    check({"seat_id": "BUS-B-019", "status": "occupied",
           "timestamp": "2026-12-05T11:05:00Z"}, "none")


CASES = [
    ("short-idle", case_short_idle),
    ("medium-idle", case_medium_idle),
    ("long-idle", case_long_idle),
    ("non-idle", case_non_idle),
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
