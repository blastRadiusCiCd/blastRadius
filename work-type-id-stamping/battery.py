#!/usr/bin/env python3
"""
Battery for work-type-id-stamping.

Exercises real behaviour of stamp.py against the charter:
- known kinds receive correct IDs
- unknown kinds become work_type_id=0 + status=UNKNOWN
- original_kind is preserved
- multiple kind field names are accepted
- JSON and JSONL modes both work

Reports per the promotion pipeline battery protocol: one
CASE <name> PASS|FAIL must|opt line per case, exit 0 only if every
must case passes.
"""

import subprocess
import json
import sys
import tempfile
from pathlib import Path


def run_stamp(input_data, mapping, jsonl=False):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        mapping_path = tmp / "mapping.json"
        with open(mapping_path, "w", encoding="utf-8") as f:
            json.dump(mapping, f, indent=2)

        if jsonl:
            input_path = tmp / "input.jsonl"
            with open(input_path, "w", encoding="utf-8") as f:
                if isinstance(input_data, list):
                    for item in input_data:
                        f.write(json.dumps(item) + "\n")
                else:
                    f.write(json.dumps(input_data) + "\n")
        else:
            input_path = tmp / "input.json"
            with open(input_path, "w", encoding="utf-8") as f:
                json.dump(input_data if isinstance(input_data, list) else [input_data], f, indent=2)

        cmd = [
            "python3",
            str(Path(__file__).parent / "stamp.py"),
            "--mapping", str(mapping_path),
            "--input", str(input_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"stamp.py failed:\n{result.stderr}")

        output = result.stdout.strip()
        if jsonl or "\n{" in output:
            return [json.loads(line) for line in output.split("\n") if line.strip()]
        return json.loads(output)


MAPPING = {
    "code": 101,
    "check": 102,
    "research": 103,
    "transport": 104,
    "smoke": 105,
    "flag-section": 201,
    "tooldef": 202,
    "view-record": 203,
    "unknown": 0
}

ITEMS = [{"kind": "smoke"}, {"kind": "check"}]


def test_known_kind():
    stamped = run_stamp({"kind": "code", "subject": "test"}, MAPPING)
    assert stamped["work_type_id"] == 101
    assert stamped["original_kind"] == "code"
    assert stamped["stamping_status"] == "stamped"


def test_unknown_kind():
    stamped = run_stamp({"kind": "nonexistent"}, MAPPING)
    assert stamped["work_type_id"] == 0
    assert stamped["stamping_status"] == "UNKNOWN"
    assert stamped["original_kind"] == "nonexistent"


def test_alternate_kind_field():
    stamped = run_stamp({"referral_kind": "research"}, MAPPING)
    assert stamped["work_type_id"] == 103


def test_list_input():
    stamped_list = run_stamp(ITEMS, MAPPING)
    assert stamped_list[0]["work_type_id"] == 105
    assert stamped_list[1]["work_type_id"] == 102


def test_jsonl_mode():
    stamped_jsonl = run_stamp(ITEMS, MAPPING, jsonl=True)
    assert len(stamped_jsonl) == 2
    assert stamped_jsonl[0]["work_type_id"] == 105


CASES = [
    ("known-kind", test_known_kind),
    ("unknown-kind", test_unknown_kind),
    ("alternate-kind-field", test_alternate_kind_field),
    ("list-input", test_list_input),
    ("jsonl-mode", test_jsonl_mode),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
