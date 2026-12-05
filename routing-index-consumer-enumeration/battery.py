#!/usr/bin/env python3
"""Battery for routing-index-consumer-enumeration.

Exercises real behaviour: runs the enumerator, validates that every
consumer from the charter is present, confirms consolidation PASS,
and verifies output files are well-formed.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_consumer_enumeration() -> None:
    tool_root = Path(__file__).parent

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        result = subprocess.run(
            ["python3", "enumerate_consumers.py", "--output-dir", str(tmp_path)],
            cwd=tool_root,
            capture_output=True,
            text=True,
            check=False,
        )

        assert result.returncode == 0, f"Tool failed:\n{result.stderr}"

        registry_path = tmp_path / "consumer-registry.json"
        report_path = tmp_path / "sweep-report.md"

        assert registry_path.exists(), "consumer-registry.json was not created"
        assert report_path.exists(), "sweep-report.md was not created"

        with open(registry_path) as f:
            registry = json.load(f)

        components = {c["component"] for c in registry["consumers"]}

        # Verify all charter consumers are present (partial match is acceptable)
        required = {
            "dispatcher.py",
            "graph-dispatcher",
            "relay-intake-record/record_append.py",
            "the-wrench",
            "grok-feeder (manifest.py, spend.py, feeder.py)",
            "assignment/battery",
            "vote_driver.py",
            "seat-burst drivers",
            "break_filer.py",
            "relay-burst-collect",
            "queue-intake",
            "courier",
            "Maintenance pre-repair grant check",
            "coverage-checker",
            "queue-watcher",
        }

        missing = required - components
        assert not missing, f"Missing consumers in registry: {missing}"

        assert registry["consolidation"]["status"] == "PASS", "Consolidation check failed"

        print("Battery PASS: routing-index-consumer-enumeration produced complete, correct registry.")
        print(f"   Consumers registered: {len(registry['consumers'])}")


CASES = [
    ("consumer-enumeration", test_consumer_enumeration),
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
