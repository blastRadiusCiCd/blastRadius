#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-flare-hash-call."""

import subprocess
import json
import sys
from pathlib import Path


def test_real_behavior() -> None:
    test_record = {
        "kind": "flare-activity",
        "subject": "flare-hash-call",
        "fingerprint": "9a426c06c32e5393",
        "call": {
            "name": "hashlib.sha256",
            "args": ["sensitive-value-0x7f4a"],
            "context": "crypto.operation"
        },
        "timestamp": "2026-12-05T12:34:56Z",
        "source": "call-log-L9"
    }

    input_jsonl = json.dumps(test_record) + "\n"

    result = subprocess.run(
        [sys.executable, "entry.py"],
        input=input_jsonl,
        capture_output=True,
        text=True,
        check=True
    )

    output = json.loads(result.stdout.strip())

    assert output["fingerprint"] == "9a426c06c32e5393", "fingerprint must be preserved"
    assert output["is_repeated_shape"] is True, "must identify known repeated shape"
    assert len(output["call_hash"]) == 16, "call_hash must be 16 hex chars"
    assert output["handled_by"] == "repscan-flare-hash-call"
    assert output["normalized"] is True
    assert output.get("recommendation") == "cache-hit"

    print("✅ Battery test passed")
    print(json.dumps(output, indent=2))

CASES = [("real-behavior", test_real_behavior)]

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
