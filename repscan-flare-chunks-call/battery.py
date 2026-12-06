#!/usr/bin/env python3
"""
Battery test for repscan-flare-chunks-call.

Exercises the tool's real behaviour with representative inputs
matching the production call shape (fingerprint ba7dcca94c61a5cb).
"""
import subprocess
import sys
import json
import tempfile
from pathlib import Path


def run_battery() -> None:
    """Run test cases exercising real tool behaviour."""
    test_cases = [
        {
            "name": "standard_chunks_call",
            "input": {
                "kind": "flare-activity",
                "subject": "flare-chunks-call",
                "fingerprint": "ba7dcca94c61a5cb",
                "call_id": "fc-74829103",
                "chunks": [
                    {"id": "chunk-1", "size": 2048},
                    {"id": "chunk-2", "size": 8192}
                ],
                "cache_hit": True
            },
            "assertions": {
                "success": True,
                "chunk_count": 2,
                "total_bytes": 10240,
                "action": "cached"
            }
        },
        {
            "name": "minimal_call",
            "input": {
                "subject": "flare-chunks-call",
                "call_id": "fc-minimal-001"
            },
            "assertions": {
                "success": True,
                "chunk_count": 0,
                "total_bytes": 0,
                "action": "cached"
            }
        }
    ]

    _failures = []
    for case in test_cases:
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
                json.dump(case["input"], tmp, indent=2)
                tmp_path = Path(tmp.name)

            result = subprocess.run(
                ["python3", "entry.py"],
                stdin=tmp_path.open("r"),
                capture_output=True,
                text=True,
                check=True
            )

            output = json.loads(result.stdout)

            for key, expected in case["assertions"].items():
                assert key in output, f"Missing key '{key}' in case '{case['name']}'"
                assert output[key] == expected, (
                    f"{case['name']}: '{key}' was {output[key]!r}, expected {expected!r}"
                )

            print(f"CASE {case['name'].replace('_', '-')} PASS must")

        except subprocess.CalledProcessError as e:
            _failures.append(case["name"])
            print(f"CASE {case['name'].replace('_', '-')} FAIL must")
            print(f"  CalledProcessError: {e.stderr}")
        except AssertionError as e:
            _failures.append(case["name"])
            print(f"CASE {case['name'].replace('_', '-')} FAIL must")
            print(f"  AssertionError: {e}")
        finally:
            if tmp_path:
                tmp_path.unlink(missing_ok=True)

    if _failures:
        print(f"\nBattery failed: {_failures}")
        sys.exit(1)
    print("\nBattery passed: repscan-flare-chunks-call behaves as designed.")


if __name__ == "__main__":
    run_battery()
