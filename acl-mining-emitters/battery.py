#!/usr/bin/env python3
"""Battery for acl-mining-emitters (CASE protocol).

Exercises the real emitter behaviour and the end-to-end flow.
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def case_emitters_unit():
    from emit import emit_all_sources
    results = emit_all_sources()
    assert len(results) == 6, f"Expected 6 sources, got {len(results)}"
    sources = {r["source"] for r in results}
    expected = {
        "pool-queue-log",
        "grok-management-log",
        "memory-daily-log",
        "nova-returns-ledger",
        "ymfm-on-node",
        "hook-cron-histories",
    }
    assert sources == expected, f"Source set mismatch: {sources - expected}"
    for r in results:
        assert r["status"] == "success"
        assert isinstance(r["events_emitted"], int)
        assert "timestamp" in r


def case_end_to_end():
    out = Path("acl_emission_manifest.json")
    if out.exists():
        out.unlink()
    result = subprocess.run(
        [sys.executable, "emit.py"],
        capture_output=True, text=True,
        cwd=Path(__file__).parent, check=False)
    assert result.returncode == 0, f"emit.py failed:\n{result.stderr}"
    assert out.exists(), "acl_emission_manifest.json was not created"
    data = json.loads(out.read_text())
    assert data["record"] == "S13"
    assert data["status"] == "completed"


CASES = [
    ("emitters-unit", case_emitters_unit),
    ("end-to-end", case_end_to_end),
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
