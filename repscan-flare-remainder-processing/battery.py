#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-flare-remainder-processing."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_real_behaviour() -> None:
    test_payload = {
        "remainders": [
            {"id": "flare-r1", "type": "remainder", "fingerprint": "6beba380d997de11"},
            {"id": "flare-r2", "type": "remainder", "fingerprint": "6beba380d997de11"},
            {"id": "flare-r3", "type": "remainder"}
        ]
    }

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        input_file = tmpdir / "input.json"
        output_file = tmpdir / "output.json"

        input_file.write_text(json.dumps(test_payload, indent=2))

        result = subprocess.run(
            [sys.executable, "process.py", str(input_file), str(output_file)],
            capture_output=True,
            text=True,
            check=True
        )

        output = json.loads(output_file.read_text())

        assert output["tool"] == "repscan-flare-remainder-processing"
        assert output["processed_count"] == 3
        assert output["deterministic"] is True
        assert output["cacheable"] is True
        assert len(output["remainders"]) == 3
        assert all(r["status"] == "resolved" for r in output["remainders"])

        print("Battery PASSED: real flare-remainder-processing behaviour exercised")
        print("Output excerpt:", json.dumps(output, indent=2)[:280] + "...")

CASES = [("real-behaviour", test_real_behaviour)]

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
