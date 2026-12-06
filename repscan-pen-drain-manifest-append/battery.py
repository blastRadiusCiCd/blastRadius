#!/usr/bin/env python3
"""Battery for repscan-pen-drain-manifest-append (CASE protocol)."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def run_tool(manifest_path, drain_path):
    return subprocess.run(
        [sys.executable, str(HERE / "main.py"),
         "--manifest", str(manifest_path), "--drain", str(drain_path)],
        capture_output=True, text=True, check=False)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def case_append_dedupes_by_id():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        manifest_path = tmp / "test_manifest.jsonl"
        drain_path = tmp / "test_drain.jsonl"
        write_jsonl(drain_path, [
            {"id": "entry-001", "type": "scan", "payload": "alpha"},
            {"id": "entry-002", "type": "scan", "payload": "beta"},
            {"id": "entry-001", "type": "scan", "payload": "duplicate-should-be-ignored"},
            {"id": "entry-003", "type": "scan", "payload": "gamma"},
        ])
        result = run_tool(manifest_path, drain_path)
        assert result.returncode == 0, result.stderr
        assert manifest_path.exists(), "manifest file was not created"
        lines = read_jsonl(manifest_path)
        assert len(lines) == 3, f"expected 3 unique items, got {len(lines)}"
        assert {item["id"] for item in lines} == {"entry-001", "entry-002", "entry-003"}
        assert "items_appended" in result.stdout
        assert "final_count" in result.stdout


def case_second_run_idempotent():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        manifest_path = tmp / "m.jsonl"
        drain_path = tmp / "d.jsonl"
        write_jsonl(drain_path, [{"id": "a"}, {"id": "b"}])
        assert run_tool(manifest_path, drain_path).returncode == 0
        result = run_tool(manifest_path, drain_path)
        assert result.returncode == 0, result.stderr
        assert len(read_jsonl(manifest_path)) == 2
        assert '"items_appended":0' in result.stdout.replace(" ", ""), result.stdout


def case_missing_drain_noop():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        result = run_tool(tmp / "m.jsonl", tmp / "absent.jsonl")
        assert result.returncode == 0, result.stderr
        assert '"items_appended":0' in result.stdout.replace(" ", ""), result.stdout


CASES = [
    ("append-dedupes-by-id", case_append_dedupes_by_id),
    ("second-run-idempotent", case_second_run_idempotent),
    ("missing-drain-noop", case_missing_drain_noop),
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
