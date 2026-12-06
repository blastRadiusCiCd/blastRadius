#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-ghw-actions-run-success."""
import subprocess
import sys
import json
import tempfile
from pathlib import Path


def test_successful_run() -> None:
    test_payload = {
        "repository": {
            "full_name": "acme/ledger"
        },
        "workflow_run": {
            "id": 987654321,
            "name": "CI/CD Pipeline",
            "conclusion": "success",
            "status": "completed"
        }
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        payload_file = tmp / "payload.json"
        payload_file.write_text(json.dumps(test_payload, indent=2))

        result = subprocess.run(
            [sys.executable, "entry.py", "--payload", str(payload_file)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent
        )

        assert result.returncode == 0, f"Non-zero exit: {result.stderr}"
        assert "succeeded" in result.stdout
        assert "CI/CD Pipeline" in result.stdout
        assert "acme/ledger" in result.stdout

        summary_file = Path("output-summary.txt")
        metadata_file = Path("output-metadata.json")

        assert summary_file.exists(), "output-summary.txt missing"
        assert metadata_file.exists(), "output-metadata.json missing"

        metadata = json.loads(metadata_file.read_text())
        assert metadata["status"] == "success"
        assert metadata["workflow"] == "CI/CD Pipeline"
        assert metadata["repository"] == "acme/ledger"

    print("battery.py: all tests passed — real behaviour exercised")

CASES = [("successful-run", test_successful_run)]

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
