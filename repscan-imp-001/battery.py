#!/usr/bin/env python3
import sys
"""Battery test for repscan-imp-001.

Exercises the real behaviour of the repetition scanner against known
imp-001 pattern examples.
"""
import unittest
import json
import tempfile
from pathlib import Path
from repscan import scan_for_repetitions


class TestRepscanImp001(unittest.TestCase):
    def test_detects_canonical_pattern(self):
        packet = """# GROK FEEDER CONTEXT PACKET
ID: tsb-d1dc4b9b-20261129
Kind: draft
Subject: imp-001
Fingerprint: 4427f533c87f9795
Repeated pattern: kind=draft subject=imp-001 fingerprint=4427f533c87f9795
"""
        report = scan_for_repetitions(packet)
        self.assertEqual(report["fingerprint"], "4427f533c87f9795")
        self.assertGreater(report["occurrences"], 1)
        self.assertEqual(report["status"], "repetition-detected")

    def test_clean_text_returns_clean(self):
        report = scan_for_repetitions("This is unrelated clean text with no imp-001.")
        self.assertEqual(report["status"], "clean")
        self.assertEqual(report["occurrences"], 0)

    def test_cli_produces_report_json(self):
        test_text = "kind=draft subject=imp-001 fingerprint=4427f533c87f9795"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            in_file = tmp_path / "test_packet.md"
            in_file.write_text(test_text)

            # Run the entry script
            import subprocess
            result = subprocess.run(
                [sys.executable, "repscan.py", str(in_file)],
                cwd=Path(__file__).parent,
                capture_output=True,
                text=True,
                check=True
            )

            report = json.loads(result.stdout)
            self.assertEqual(report["tool"], "repscan-imp-001")
            self.assertGreater(report["occurrences"], 0)


def _r2_wrap(fn):
    r = fn()
    if isinstance(r, int) and r != 0:
        raise AssertionError(f"case returned {r}")

def _r2_unittest(cls, method):
    inst = cls(method)
    inst.setUp()
    try:
        getattr(inst, method)()
    finally:
        inst.tearDown()

CASES = [
    ("detects_canonical_pattern", lambda: _r2_unittest(TestRepscanImp001, 'test_detects_canonical_pattern')),
    ("clean_text_returns_clean", lambda: _r2_unittest(TestRepscanImp001, 'test_clean_text_returns_clean')),
    ("cli_produces_report_json", lambda: _r2_unittest(TestRepscanImp001, 'test_cli_produces_report_json'))
]

if __name__ == "__main__":
    failed = 0
    for _name, _fn in CASES:
        try:
            _r2_wrap(_fn)
        except SystemExit as e:
            if e.code in (0, None):
                print(f"CASE {_name} PASS must")
            else:
                failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {e.code}")
        except Exception as e:
            failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if failed else 0)

