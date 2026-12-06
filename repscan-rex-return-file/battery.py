#!/usr/bin/env python3
"""Battery test for repscan-rex-return-file.

Exercises real behaviour with a representative return file and
validates the emitted structured record.
"""

import subprocess
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def run_battery() -> None:
    with TemporaryDirectory() as td:
        tmp_dir = Path(td)
        test_file = tmp_dir / "ARCH-000085-RETURN.txt"

        test_content = """# Rex Return File
ARCH-000085

Status: RETURNED
Date: 2026-12-05
Notes: All findings addressed. File returned to owner.
Signature: Rex
"""

        test_file.write_text(test_content)

        tool_path = Path(__file__).parent / "entry.py"

        result = subprocess.run(
            [sys.executable, str(tool_path), str(test_file)],
            capture_output=True,
            text=True,
            check=True,
        )

        output = json.loads(result.stdout.strip())

        assert output["kind"] == "intake", f"Unexpected kind: {output.get('kind')}"
        assert output["subject"] == "rex-return-file"
        assert output["status"] == "processed"
        assert output["source_file"] == "ARCH-000085-RETURN.txt"
        assert output["content_length"] == len(test_content)
        assert "processed_at" in output

        print("✅ Battery passed for repscan-rex-return-file")
        print(f"   Processed {output['source_file']} successfully.")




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
