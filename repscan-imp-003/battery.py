#!/usr/bin/env python3
import sys
"""Battery for repscan-imp-003.

Exercises the tool's real behaviour as declared in the manifest.
"""

import subprocess
import json
from pathlib import Path
import tempfile


def test_real_behavior():
    """Run the tool against realistic input and assert outputs match manifest."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        input_md = tmp / "input.md"
        input_md.write_text("""# Test Document for IMP-003

Repeated pattern detected.
This is the third occurrence of the exact shape.
Fingerprint: c43a08fc22c40499.
""")

        result = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "scan.py"), str(input_md)],
            cwd=tmp,
            capture_output=True,
            text=True,
            check=True
        )

        report_path = tmp / "scan-report.json"
        resolution_path = tmp / "resolution.md"

        assert report_path.exists(), "scan-report.json was not produced"
        assert resolution_path.exists(), "resolution.md was not produced"

        report = json.loads(report_path.read_text())

        assert report["fingerprint"] == "c43a08fc22c40499"
        assert report["occurrences"] == 3
        assert report["status"] == "replaced"
        assert "repscan-imp-003" in report["recommendation"]

        print("✓ Battery passed")
        print("  Fingerprint:", report["fingerprint"])
        print("  Status:", report["status"])
        print("  Resolution file written")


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
    ("real_behavior", lambda: test_real_behavior())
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

