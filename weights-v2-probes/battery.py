#!/usr/bin/env python3
"""Battery test exercising the real behaviour of weights-v2-probes."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> None:
    print("=== weights-v2-probes battery ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        probe_file = tmp / "probe-specs.jsonl"

        # Synthetic probes exercising free/tool tier paths and deterministic outcomes
        probes = [
            {"id": "p001", "tier": "free", "task": "What is 2+2?", "expected_success": True},
            {"id": "p002", "tier": "tool", "task": "Capital of France?", "expected_success": True},
            {"id": "p003", "tier": "free", "task": "Deliberate contradiction test", "expected_success": False},
            {"id": "p004", "tier": "paid", "task": "Should be skipped", "expected_success": True},
        ]

        with open(probe_file, "w", encoding="utf-8") as f:
            for p in probes:
                f.write(json.dumps(p) + "\n")

        output_file = tmp / "battery_results.jsonl"

        result = subprocess.run(
            [
                sys.executable,
                "weights_v2_probes.py",
                "--probes",
                str(probe_file),
                "--output",
                str(output_file),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        print("STDOUT:\n", result.stdout)
        if result.stderr:
            print("STDERR:\n", result.stderr)

        assert result.returncode == 0, f"Tool failed with code {result.returncode}"

        assert output_file.exists(), "Output file was not created"
        results = [json.loads(line) for line in open(output_file, encoding="utf-8")]

        assert len(results) == 3, f"Expected 3 free/tool probes, got {len(results)}"
        assert all(r["tier"] in ("free", "tool") for r in results), "Paid probe was not filtered"

        success_ids = {r["probe_id"] for r in results if r["success"]}
        assert "p001" in success_ids, "Deterministic math probe should succeed"
        assert "p002" in success_ids, "Deterministic geography probe should succeed"

        print(f"PASSED: {len(results)} probes exercised correctly")
        print("Battery complete.")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (main())),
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
