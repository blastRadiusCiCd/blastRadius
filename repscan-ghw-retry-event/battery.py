#!/usr/bin/env python3
"""Battery test exercising the tool's real behaviour via its declared entry point."""
import json
import subprocess
import sys
from pathlib import Path


def run_with_input(event: dict) -> dict:
    """Invoke the production entry point with the given event."""
    proc = subprocess.run(
        ["python3", "main.py"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
        check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(f"main.py failed: {proc.stderr}")
    return json.loads(proc.stdout)


def test_retry_event() -> None:
    event = {
        "kind": "github-worker-activity",
        "subject": "ghw-retry-event",
        "timestamp": "2026-11-29T14:22:10Z",
        "payload": {
            "retry_id": "r-7c9bb6b9",
            "original_failure": "timeout"
        }
    }
    result = run_with_input(event)

    assert result["status"] == "matched", f"Unexpected status: {result}"
    assert result["fingerprint"] == "f54f511605214653"
    assert result["action"] == "handle_as_retry"
    assert result["deterministic"] is True
    print("✓ ghw-retry-event correctly matched and replaced keeper passes")


def test_non_matching_event() -> None:
    event = {
        "kind": "github-worker-activity",
        "subject": "different-event",
        "timestamp": "2026-11-29T14:22:10Z"
    }
    result = run_with_input(event)

    assert result["status"] == "no_match"
    print("✓ non-matching event correctly identified")


def main() -> None:
    test_retry_event()
    test_non_matching_event()
    print("\nBattery passed: repscan-ghw-retry-event behaves deterministically.")

CASES = [("retry-event", test_retry_event), ("non-matching-event", test_non_matching_event)]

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
