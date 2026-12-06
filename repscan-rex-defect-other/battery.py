#!/usr/bin/env python3
"""Battery test for repscan-rex-defect-other.

Exercises the tool's real behaviour with a representative rex-defect-other
activity and validates the emitted disposition.
"""

import json
import subprocess
import tempfile
from pathlib import Path


def run_battery() -> None:
    """Run the tool against a canonical test case."""
    test_activity = {
        "kind": "rex-activity",
        "subject": "rex-defect-other",
        "fingerprint": "029c41b3fbe0a0c1",
        "id": "rex-defect-other-20261205-001",
        "data": {
            "defect_type": "unspecified",
            "description": "Robert system produced an unrecognized defect pattern during ratification.",
            "severity": "medium"
        }
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        input_path = workdir / "rex-activity.json"
        output_path = workdir / "disposition.json"

        with open(input_path, "w", encoding="utf-8") as f:
            json.dump(test_activity, f, indent=2)

        result = subprocess.run(
            ["python3", str(Path(__file__).parent / "main.py")],
            cwd=workdir,
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode != 0:
            print("Tool failed with stderr:")
            print(result.stderr)
            raise AssertionError(f"Non-zero exit code: {result.returncode}")

        if not output_path.exists():
            raise AssertionError("Tool did not produce disposition.json")

        with open(output_path, encoding="utf-8") as f:
            disposition = json.load(f)

        assert disposition["subject"] == "rex-defect-other", \
            "Wrong subject in disposition"
        assert disposition["destination"] == "phone", \
            "Must route unclassified defects to phone"
        assert disposition["reason"] == "unclassified-defect", \
            "Must declare reason as unclassified-defect"
        assert disposition["fingerprint"] == "029c41b3fbe0a0c1", \
            "Must preserve original fingerprint"
        assert "processed_by" in disposition, \
            "Must record which tool produced the disposition"

    print("✓ repscan-rex-defect-other battery test passed")
    print("  - Correctly identified rex-defect-other activity")
    print("  - Produced valid disposition routing to phone")
    print("  - Preserved fingerprint and context")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (run_battery())),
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
