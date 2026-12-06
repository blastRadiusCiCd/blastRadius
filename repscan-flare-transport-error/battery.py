#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-flare-transport-error."""
import subprocess
import json
import sys
from pathlib import Path


def run_battery() -> None:
    print("=== Battery: repscan-flare-transport-error ===")

    test_events = [
        {
            "kind": "flare-activity",
            "subject": "flare-transport-error",
            "fingerprint": "a744db99889ee510",
            "message": "connection reset by peer",
            "timestamp": "2026-12-05T08:12:00Z"
        },
        {
            "kind": "flare-activity",
            "subject": "flare-transport-error",
            "fingerprint": "a744db99889ee510",
            "message": "timeout after 30s",
            "timestamp": "2026-12-05T08:13:00Z"
        },
        {
            "kind": "flare-activity",
            "subject": "flare-transport-error",
            "fingerprint": "a744db99889ee510",
            "message": "connection reset by peer",
            "timestamp": "2026-12-05T08:15:00Z"
        }
    ]

    tool_path = Path(__file__).parent / "entry.py"

    result = subprocess.run(
        [sys.executable, str(tool_path)],
        input=json.dumps(test_events),
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0:
        print("Tool failed:")
        print(result.stderr)
        sys.exit(1)

    print("Tool stdout:")
    print(result.stdout)

    # Validate key properties
    report_part = result.stdout.split("--- PHONE MESSAGE ---")[0].strip()
    report = json.loads(report_part)

    assert report["fingerprint"] == "a744db99889ee510", "Fingerprint must be preserved"
    assert report["total_occurrences"] == 3, "Must count all input events"
    assert report["unique_contexts"] == 2, "Must group repeated contexts"
    assert "actionable" in report["status"], "Must produce actionable status"
    assert "transport layer" in report["recommendation"].lower(), "Must give domain-appropriate recommendation"

    print("✅ Battery tests passed — tool behaves deterministically and matches charter requirements.")

CASES = [("transport-error-report", run_battery)]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if _failed else 0)
