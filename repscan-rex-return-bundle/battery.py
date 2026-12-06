#!/usr/bin/env python3
"""
Battery test exercising real behaviour of repscan-rex-return-bundle.
Invokes the production entrypoint via subprocess.
"""

import unittest
import subprocess
import tempfile
import json
from pathlib import Path


class TestRepscanRexReturnBundle(unittest.TestCase):
    def test_real_behaviour(self):
        sample = {
            "kind": "rex-return-bundle",
            "subject": "rex-return-bundle",
            "fingerprint": "543ac08120150d96",
            "return_bundle": {
                "id": "RB-TEST-001",
                "items": [
                    {"sku": "X100", "qty": 2},
                    {"sku": "X200", "qty": 5}
                ],
                "status": "PENDING",
                "reason": "overstock"
            },
            "source_file": "pen-output:ARCH-000072-RETURN-BUNDLE.json"
        }

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_file = root / "input-bundle.json"
            output_file = root / "processed.json"

            with open(input_file, "w") as f:
                json.dump(sample, f, indent=2)

            result = subprocess.run(
                [
                    "python3", "process.py",
                    "--input", str(input_file),
                    "--output", str(output_file)
                ],
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent
            )

            self.assertEqual(result.returncode, 0, result.stderr)

            self.assertTrue(output_file.exists())

            with open(output_file) as f:
                processed = json.load(f)

            self.assertEqual(processed["processed_by"], "repscan-rex-return-bundle")
            self.assertIn("processed_at", processed)
            self.assertEqual(processed["return_bundle"]["item_count"], 2)
            self.assertEqual(processed["return_bundle"]["processing_status"], "BUNDLED")
            self.assertTrue(processed["return_bundle"]["validated"])

    def test_error_on_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    "python3", "process.py",
                    "--input", "/nonexistent/file.json",
                    "--output", "/tmp/out.json"
                ],
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent
            )
            self.assertNotEqual(result.returncode, 0)




def _run_one(_method):
    import unittest as _ut
    _suite = _ut.TestSuite()
    _suite.addTest(TestRepscanRexReturnBundle(_method))
    _res = _ut.TextTestRunner(verbosity=1).run(_suite)
    assert _res.wasSuccessful(), f"unittest {_method} failed"


# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: _run_one("test_real_behaviour")),
    ("error-on-missing-file", lambda: _run_one("test_error_on_missing_file")),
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
