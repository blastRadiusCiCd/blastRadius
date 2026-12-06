#!/usr/bin/env python3
"""Battery for repscan-for-phoenix-intake-check (CASE protocol)."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent

ENTRIES = [
    {"kind": "phoenix-activity", "subject": "for-phoenix-intake-check", "fingerprint": "f65f0bdd133db035", "pass": "lex-loop@20261125-1841-L201"},
    {"kind": "phoenix-activity", "subject": "for-phoenix-intake-check", "fingerprint": "f65f0bdd133db035", "pass": "lex-loop@20261125-1846-L202"},
    {"kind": "phoenix-activity", "subject": "for-phoenix-intake-check", "fingerprint": "f65f0bdd133db035", "pass": "lex-loop@20261125-1851-L203"},
    {"kind": "phoenix-activity", "subject": "for-phoenix-intake-check", "fingerprint": "f65f0bdd133db035", "pass": "lex-loop@20261125-1856-L204"},
    {"kind": "other", "subject": "unrelated"},
]


def run_scan(entries):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        log_path = tmp / "log.jsonl"
        out_path = tmp / "scan_result.json"
        log_path.write_text("".join(json.dumps(e) + "\n" for e in entries))
        result = subprocess.run(
            [sys.executable, str(HERE / "repscan.py"),
             "--log", str(log_path), "--output", str(out_path)],
            capture_output=True, text=True, check=False)
        assert result.returncode == 0, f"repscan failed: {result.stderr}"
        return json.loads(result.stdout)


def case_counts_matching_occurrences():
    output = run_scan(ENTRIES)
    assert output["occurrences"] == 4, f"expected 4 matches, got {output['occurrences']}"
    assert output["status"] in ("pass", "monitor", "insufficient_data")
    assert "recommendation" in output


def case_no_matches():
    output = run_scan([{"kind": "other", "subject": "unrelated"}])
    assert output["occurrences"] == 0, output
    assert output["status"] == "insufficient_data", output


def case_missing_log_errors():
    result = subprocess.run(
        [sys.executable, str(HERE / "repscan.py"), "--log", "/nonexistent/nope.jsonl"],
        capture_output=True, text=True, check=False)
    assert result.returncode != 0, "missing log must exit nonzero"


CASES = [
    ("counts-matching-occurrences", case_counts_matching_occurrences),
    ("no-matches", case_no_matches),
    ("missing-log-errors", case_missing_log_errors),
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
