#!/usr/bin/env python3
"""
Battery test exercising real behaviour of repscan-util-pen-idle-legal.
"""
import json
import subprocess
import tempfile
from pathlib import Path


def test_util_pen_idle_legal_resolution():
    sample_activity = {
        "id": "util-act-98765",
        "kind": "utilization-activity",
        "subject": "util-pen-idle-legal",
        "fingerprint": "dfae7f085350de7a",
        "hours": 4.5,
        "status": "pending"
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        input_file = tmp / "flagged_activities.jsonl"
        output_file = tmp / "resolutions.jsonl"

        with open(input_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(sample_activity) + "\n")

        result = subprocess.run(
            [
                "python3", "run.py",
                "--input", str(input_file),
                "--output", str(output_file)
            ],
            capture_output=True,
            text=True,
            check=False
        )

        assert result.returncode == 0, f"Tool failed: {result.stderr}"

        assert output_file.exists(), "Output file was not created"

        with open(output_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 1, "Expected exactly one resolution record"
            resolution = json.loads(lines[0].strip())

        assert resolution["activity_id"] == "util-act-98765"
        assert resolution["resolution"] == "approved"
        assert resolution["category"] == "idle_legal"
        assert resolution["tool"] == "repscan-util-pen-idle-legal"
        assert "legal approval" in resolution["reason"].lower()

    print("Battery passed: repscan-util-pen-idle-legal produces correct deterministic resolution")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (test_util_pen_idle_legal_resolution())),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
