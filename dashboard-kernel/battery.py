#!/usr/bin/env python3
"""Battery for dashboard-kernel (CASE protocol).

Preserves the author battery's assertions: agents.json is produced as the
sole bus payload with non-None kind/subject/fingerprint, dashboard-v1 kind,
metadata with consolidated_from, and the payload's agents carried through.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "kernel.py"


def generate():
    tmp = Path(tempfile.mkdtemp(prefix="kernel-battery-"))
    payload = {
        "agents": [
            {"id": "a1", "name": "Alpha", "status": "active"},
            {"id": "a2", "name": "Beta", "status": "inactive"},
        ],
        "imperatives": ["deterministic output", "single source of truth"],
    }
    payload_file = tmp / "payload.json"
    payload_file.write_text(json.dumps(payload, indent=2))
    result = subprocess.run(
        [sys.executable, str(ENTRY), str(payload_file)],
        capture_output=True, text=True, cwd=tmp, timeout=60)
    assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
    agents_file = tmp / "agents.json"
    assert agents_file.exists(), "agents.json was not generated"
    return json.loads(agents_file.read_text())


def case_payload_contract():
    output = generate()
    assert output.get("kind") is not None
    assert output.get("subject") is not None
    assert output.get("fingerprint") is not None
    assert output["kind"] == "dashboard-v1"
    assert "metadata" in output
    assert "consolidated_from" in output["metadata"]


def case_agents_carried():
    output = generate()
    assert len(output["agents"]) == 2


CASES = [
    ("payload-contract", case_payload_contract),
    ("agents-carried", case_agents_carried),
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
