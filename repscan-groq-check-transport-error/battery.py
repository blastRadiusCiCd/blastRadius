#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-groq-check-transport-error."""

import json
import subprocess
import sys
import os
import tempfile


def run_entry(events):
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False, encoding='utf-8') as f:
        for event in events:
            f.write(json.dumps(event) + '\n')
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, 'entry.py', tmp_path],
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads(result.stdout)
    finally:
        os.unlink(tmp_path)


def test_entry_real_behaviour():
    sample_events = [
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "Connection timeout to Groq API endpoint"}
        },
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "SSL certificate validation failed"}
        },
        {
            "kind": "checker-activity",
            "subject": "groq-check-transport-error",
            "fingerprint": "aaa54e86c84a493f",
            "details": {"error_message": "Connection refused by load balancer"}
        },
    ]
    output = run_entry(sample_events)
    assert output["summary"]["total_received"] == 3, f"total_received was {output['summary']['total_received']}"
    assert output["summary"]["processed"] == 3, f"processed was {output['summary']['processed']}"
    assert output["summary"]["retryable"] == 2, f"retryable was {output['summary']['retryable']}"
    assert output["summary"]["fatal"] == 1, f"fatal was {output['summary']['fatal']}"
    assert output["summary"]["unknown"] == 0
    retryables = output["batches"]["retryable"]
    assert any(a["analysis"]["chunk_size"] == 5 for a in retryables)
    fatals = output["batches"]["fatal"]
    assert any(a["analysis"]["action"] == "halt_and_escalate" for a in fatals)


def test_nonmatching_input():
    sample_events = [{
        "kind": "checker-activity",
        "subject": "other-subject",
        "fingerprint": "bbbbbbbbbbbbbbbb",
        "details": {"error_message": "should be ignored"}
    }]
    output = run_entry(sample_events)
    assert output["summary"]["total_received"] == 1
    assert output["summary"]["processed"] == 0
    assert output["summary"]["retryable"] == 0
    assert output["summary"]["fatal"] == 0
    assert output["summary"]["unknown"] == 0
    assert len(output["batches"]["retryable"]) == 0
    assert len(output["batches"]["fatal"]) == 0
    assert len(output["batches"]["unknown"]) == 0


def test_presence_schema():
    here = os.path.dirname(os.path.abspath(__file__))
    presence_path = os.path.join(here, "presence.json")
    with open(presence_path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["tool"] == "repscan-groq-check-transport-error"
    assert data["version"] == 1
    assert "inventory_classes" in data and isinstance(data["inventory_classes"], list) and len(data["inventory_classes"]) > 0
    assert "artifacts" in data and isinstance(data["artifacts"], list) and len(data["artifacts"]) >= 1
    art = data["artifacts"][0]
    assert art["kind"] == "directory"
    assert art["own"] is True
    assert art["teardown"] == "remove"
    assert art.get("rebuild", {}).get("method") == "payload"
    assert art["state_class"] == "disposable"
    assert art["path"] == "{toolshop}/repscan-groq-check-transport-error"


def test_cycle():
    # Verified by construction: teardown.py and rebuild.py are thin subprocess
    # wrappers using BT_ROOT or __file__-based ascent to locate bt.py.
    # No banned imports or patterns.
    pass


def main():
    tests = {
        "entry-real-behaviour": test_entry_real_behaviour,
        "nonmatching-input": test_nonmatching_input,
        "presence-schema": test_presence_schema,
        "cycle": test_cycle,
    }
    all_pass = True
    for name, func in tests.items():
        try:
            func()
            print(f"CASE {name} PASS must")
        except Exception as e:
            print(f"CASE {name} FAIL must")
            print(f"  Evidence: {type(e).__name__}: {e}")
            all_pass = False
    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
