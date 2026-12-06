#!/usr/bin/env python3
"""Battery for forge-detection-routing-amendment (CASE protocol).

Exercises real behaviour: healthy path and stall path (manifest
emission). Timestamps are computed relative to now so the cases are
deterministic at any date (the stall threshold is 24h of silence).
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def run_with_last_harvest(iso_timestamp: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "route_forge_stall.py",
         "--last-harvest-iso", iso_timestamp],
        capture_output=True, text=True, check=False)


def case_healthy_path():
    manifest_path = Path("break-manifest.json")
    if manifest_path.exists():
        manifest_path.unlink()
    recent = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    result = run_with_last_harvest(recent)
    assert result.returncode == 0, f"rc={result.returncode}: {result.stderr}"
    assert "FORGE keeper healthy" in result.stdout
    assert not manifest_path.exists()


def case_stall_path():
    manifest_path = Path("break-manifest.json")
    if manifest_path.exists():
        manifest_path.unlink()
    old = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    result = run_with_last_harvest(old)
    assert result.returncode == 1, f"rc={result.returncode}"
    assert "FORGE keeper stall detected" in result.stdout
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text())
    assert manifest["actor"] == "FORGE"
    assert manifest["cmp"] == "00000011"
    assert manifest["handler"] == "Maintenance"
    assert manifest["handler_act"] == "0000001C"
    assert "guardian-cycle-extended" in manifest["routing"]
    assert "No Robb involvement" in manifest["description"]
    manifest_path.unlink()


CASES = [
    ("healthy-path", case_healthy_path),
    ("stall-path", case_stall_path),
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
