#!/usr/bin/env python3
import sys
"""Battery test exercising real behaviour of repscan-groq-payload-too-large."""

import json
import subprocess
import tempfile
from pathlib import Path


def test_chunking_behaviour():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        original_cwd = Path.cwd()
        try:
            # Create realistic oversized test case
            large_content = "=== CHECKER LOG LINE ===\nRepeated error pattern simulation.\n" * 6000
            test_activity = {
                "kind": "checker-activity",
                "subject": "groq-payload-too-large",
                "fingerprint": "5e0daae5b3f05cf5",
                "content": large_content,
                "error": "payload too large"
            }

            activity_path = tmp_path / "activity.json"
            activity_path.write_text(json.dumps(test_activity, indent=2))

            tool_path = Path(__file__).parent / "main.py"

            result = subprocess.run(
                [sys.executable, str(tool_path), str(activity_path)],
                cwd=tmp_path,
                capture_output=True,
                text=True,
                check=True
            )

            print("Tool stdout:\n", result.stdout)

            result_path = tmp_path / "result.json"
            assert result_path.exists(), "result.json missing"

            with open(result_path) as f:
                result_data = json.load(f)

            assert result_data["status"] == "chunked"
            assert result_data["num_chunks"] >= 3
            assert result_data["fingerprint"] == "5e0daae5b3f05cf5"

            chunks_dir = tmp_path / "chunks"
            assert chunks_dir.exists(), "chunks/ directory missing"
            chunk_files = sorted(chunks_dir.glob("chunk_*.json"))
            assert len(chunk_files) == result_data["num_chunks"]

            print(f"Battery PASSED: produced {result_data['num_chunks']} chunks from {result_data['original_size_chars']:,} characters.")

        finally:
            # Ensure we restore cwd if needed by other tests
            pass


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
    ("chunking_behaviour", lambda: test_chunking_behaviour())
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

