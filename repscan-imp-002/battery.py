#!/usr/bin/env python3
import sys
"""Battery test exercising repscan-imp-002 real behaviour."""

import json
import subprocess
import tempfile
from pathlib import Path


def test_behavior() -> None:
    test_content = """# IMP-002 Draft Example

This section contains the repetitive pattern that triggered previous passes.

This section contains the repetitive pattern that triggered previous passes.

Final note on IMP-002 implementation.
"""

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        draft_path = td / "draft.md"
        draft_path.write_text(test_content, encoding="utf-8")

        # Execute tool in isolated directory
        subprocess.run(
            [sys.executable, str(Path(__file__).parent / "repscan.py")],
            cwd=td,
            check=True,
            capture_output=True,
            text=True,
        )

        report = json.loads((td / "report.json").read_text(encoding="utf-8"))
        revised = (td / "revised.md").read_text(encoding="utf-8")

        assert report["fingerprint"] == "81f029174dc664f1"
        assert report["occurrences_detected"] >= 2
        assert report["status"] == "processed"
        assert "standardized section" in revised
        assert "replaces_passes" in report

        print("Battery passed: repscan-imp-002 correctly detects fingerprint")
        print("                applies deterministic revision, and produces")
        print("                expected report.json and revised.md.")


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
    ("behavior", lambda: test_behavior())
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

