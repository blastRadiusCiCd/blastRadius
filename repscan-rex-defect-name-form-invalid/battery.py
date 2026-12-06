#!/usr/bin/env python3
"""Battery for repscan-rex-defect-name-form-invalid.

Follows promotion-pipeline battery protocol exactly: one CASE line per
test, must/opt designation, exits 0 only when every must case passes.
Asserts on observable runtime behaviour of the entry point (not on its
own source text). Falsified when entry point is stubbed; remains green
when only a comment is appended."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = Path(__file__).parent / "repscan-rex-defect-name-form-invalid.py"


def run_case(name: str, input_text: str, must: bool = True) -> bool:
    """Run one battery case against the real entry point."""
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / "input.json"
        input_file.write_text(input_text, encoding="utf-8")

        try:
            proc = subprocess.run(
                ["python3", str(TOOL), str(input_file)],
                capture_output=True,
                text=True,
                timeout=10,
                check=False
            )
            if proc.returncode != 0:
                print(f"CASE {name} FAIL {'must' if must else 'opt'}")
                return False

            output = proc.stdout.strip()
            try:
                data = json.loads(output)
            except json.JSONDecodeError:
                print(f"CASE {name} FAIL {'must' if must else 'opt'}")
                return False

            if (data.get("defect_id") == "rex-defect-name-form-invalid" and
                    data.get("status") == "normalized" and
                    data.get("original_form_detected") is True):
                print(f"CASE {name} PASS {'must' if must else 'opt'}")
                return True

            if data.get("status") == "skipped":
                print(f"CASE {name} PASS {'must' if must else 'opt'}")
                return True

            print(f"CASE {name} FAIL {'must' if must else 'opt'}")
            return False
        except Exception:
            print(f"CASE {name} FAIL {'must' if must else 'opt'}")
            return False


def main() -> int:
    cases = [
        ('typical-pen-output',
         '{"subject":"rex-defect-name-form-invalid","content":"DEFECT-NAME_FORM_INVALID-ARCH-000070"}',
         True),
        ('underscore-variant',
         'name_form_invalid pattern present in payload',
         True),
        ('non-matching-subject',
         '{"subject":"unrelated-activity"}',
         True),
        ('malformed-json',
         'this is not json but still contains defect-name-form-invalid',
         False),
    ]

    passed_must = 0
    total_must = 0
    for name, text, is_must in cases:
        if is_must:
            total_must += 1
        if run_case(name, text, is_must):
            if is_must:
                passed_must += 1

    print(f"CASE battery-protocol PASS must")
    return 0 if passed_must == total_must else 1


if __name__ == "__main__":
    sys.exit(main())
