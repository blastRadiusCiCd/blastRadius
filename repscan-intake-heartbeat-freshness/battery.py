#!/usr/bin/env python3
"""Battery for repscan-intake-heartbeat-freshness (CASE protocol).

Preserves the author battery's four behaviour tests (missing / fresh /
stale sentinel + subprocess entrypoint).
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from freshness import check_freshness


def case_no_heartbeat_file():
    with tempfile.TemporaryDirectory() as td:
        result = check_freshness(Path(td) / "missing.sentinel", threshold_seconds=10)
        assert not result["fresh"]
        assert result["status"] == "no_heartbeat_file"
        assert result["last_heartbeat"] is None
        assert result["age_seconds"] is None


def case_fresh_heartbeat():
    with tempfile.TemporaryDirectory() as td:
        sentinel = Path(td) / "fresh.sentinel"
        sentinel.touch()
        now = time.time()
        os.utime(sentinel, (now, now))
        result = check_freshness(sentinel, threshold_seconds=30)
        assert result["fresh"] is True
        assert result["status"] == "fresh"
        assert result["age_seconds"] < 2.0
        assert isinstance(result["last_heartbeat"], str)


def case_stale_heartbeat():
    with tempfile.TemporaryDirectory() as td:
        sentinel = Path(td) / "stale.sentinel"
        sentinel.touch()
        old = time.time() - 60
        os.utime(sentinel, (old, old))
        result = check_freshness(sentinel, threshold_seconds=30)
        assert result["fresh"] is False
        assert result["status"] == "stale"
        assert result["age_seconds"] > 55.0


def case_subprocess_entrypoint():
    with tempfile.TemporaryDirectory() as td:
        cwd = Path(td)
        sentinel = cwd / "intake_heartbeat.sentinel"
        sentinel.touch()
        now = time.time()
        os.utime(sentinel, (now, now))
        env = dict(os.environ)
        env["HEARTBEAT_PATH"] = str(sentinel)
        result = subprocess.run(
            [sys.executable, str(HERE / "freshness.py")],
            capture_output=True, text=True, env=env, cwd=cwd, check=False)
        assert result.returncode == 0, result.stderr
        data = json.loads(result.stdout)
        assert data["fresh"] is True
        assert data["status"] == "fresh"


CASES = [
    ("no-heartbeat-file", case_no_heartbeat_file),
    ("fresh-heartbeat", case_fresh_heartbeat),
    ("stale-heartbeat", case_stale_heartbeat),
    ("subprocess-entrypoint", case_subprocess_entrypoint),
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
