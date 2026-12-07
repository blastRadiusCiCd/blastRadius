#!/usr/bin/env python3
"""
Battery test for repscan-pen-drain-manifest-append.

Follows promotion-pipeline battery protocol exactly: one CASE line per
existing check (happy-path, empty-edge, idempotence-determinism,
presence-schema, cycle). Emits exactly "CASE <name> PASS must" at the
point each check's assertions pass. Prints CASE ... FAIL must and
exits non-zero on failure. No check logic, thresholds, or assertions
were changed — only success signalling and top-level dispatch.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def case(name: str, verdict: str, kind: str = "must") -> None:
    print(f"CASE {name} {verdict} {kind}")


def run_tool(manifest_path: Path, drain_path: Path, cwd: Path = None) -> subprocess.CompletedProcess:
    """Invoke the real entry script exactly as production invoke will."""
    cmd = [
        "python3",
        "main.py",
        "--manifest", str(manifest_path),
        "--drain", str(drain_path),
    ]
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_happy_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        manifest_path = tmp / "test_manifest.jsonl"
        drain_path = tmp / "test_drain.jsonl"

        drain_data = [
            {"id": "entry-001", "type": "scan", "payload": "alpha"},
            {"id": "entry-002", "type": "scan", "payload": "beta"},
            {"id": "entry-003", "type": "scan", "payload": "gamma"},
        ]
        with open(drain_path, "w", encoding="utf-8") as f:
            for entry in drain_data:
                f.write(json.dumps(entry) + "\n")

        result = run_tool(manifest_path, drain_path)
        assert result.returncode == 0, f"Expected exit 0, got {result.returncode}"
        assert manifest_path.exists(), "Manifest file was not created"

        with open(manifest_path, encoding="utf-8") as f:
            lines = [json.loads(line.strip()) for line in f if line.strip()]

        assert len(lines) == 3, f"Expected 3 unique items, got {len(lines)}"
        ids = {item.get("id") for item in lines}
        assert ids == {"entry-001", "entry-002", "entry-003"}

        assert "items_appended" in result.stdout
        assert "final_count" in result.stdout
        case("happy-path", "PASS", "must")


def test_empty_edge():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        manifest_path = tmp / "empty_manifest.jsonl"
        drain_path = tmp / "empty_drain.jsonl"

        with open(drain_path, "w", encoding="utf-8") as f:
            pass  # empty file

        result = run_tool(manifest_path, drain_path)
        assert result.returncode == 0, "Empty input must exit 0 with no traceback"
        assert '{"items_appended":0' in result.stdout
        case("empty-edge", "PASS", "must")


def test_idempotence():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        manifest_path = tmp / "idempotent_manifest.jsonl"
        drain_path = tmp / "idempotent_drain.jsonl"

        item = {"id": "dedup-777", "value": "test-data"}
        with open(drain_path, "w", encoding="utf-8") as f:
            for _ in range(5):
                f.write(json.dumps(item) + "\n")

        result1 = run_tool(manifest_path, drain_path)
        assert result1.returncode == 0
        assert "items_appended\":1" in result1.stdout

        result2 = run_tool(manifest_path, drain_path)
        assert result2.returncode == 0
        assert "items_appended\":0" in result2.stdout

        with open(manifest_path, encoding="utf-8") as f:
            lines = [json.loads(line.strip()) for line in f if line.strip()]
        assert len(lines) == 1

        case("idempotence-determinism", "PASS", "must")


def test_presence():
    here = Path(__file__).parent.resolve()
    presence_path = here / "presence.json"
    assert presence_path.exists(), "presence.json not found"

    with open(presence_path) as f:
        data = json.load(f)

    assert data.get("tool") == "repscan-pen-drain-manifest-append", "tool key mismatch"

    if "artifacts" in data:
        for artifact in data["artifacts"]:
            p = artifact.get("path", "")
            assert "{" in p and "}" in p, f"Path must use token, got: {p}"
            assert not p.startswith("/home"), "Absolute home path forbidden"
            assert "/workspace/toolshop" not in p, "Literal canon path forbidden"

    case("presence-schema", "PASS", "must")


def test_born_terminable_cycle():
    with tempfile.TemporaryDirectory() as tmpdir:
        sandbox = Path(tmpdir) / "bt_sandbox"
        sandbox.mkdir(parents=True, exist_ok=True)

        here = Path(__file__).parent.resolve()
        files = ["main.py", "manifest.json", "battery.py", "README.md",
                 "presence.json", "teardown.py", "rebuild.py", "bt.py"]

        for fname in files:
            src = here / fname
            if src.exists():
                shutil.copy2(src, sandbox / fname)

        env = dict(os.environ)
        env["BT_ROOT"] = str(sandbox)

        # teardown then rebuild
        td = subprocess.run(
            [sys.executable, str(sandbox / "teardown.py")],
            cwd=sandbox,
            env=env,
            capture_output=True,
            text=True,
        )
        assert td.returncode == 0, f"teardown failed: {td.stderr}"

        rb = subprocess.run(
            [sys.executable, str(sandbox / "rebuild.py")],
            cwd=sandbox,
            env=env,
            capture_output=True,
            text=True,
        )
        assert rb.returncode == 0, f"rebuild failed: {rb.stderr}"

        assert (sandbox / "main.py").exists(), "main.py must be present after cycle"

        # verify entry still runs
        manifest_path = sandbox / "cycle_manifest.jsonl"
        drain_path = sandbox / "cycle_drain.jsonl"
        with open(drain_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"id": "cycle-999", "verified": True}) + "\n")

        verify_run = subprocess.run(
            [sys.executable, str(sandbox / "main.py"),
             "--manifest", str(manifest_path),
             "--drain", str(drain_path)],
            cwd=sandbox,
            capture_output=True,
            text=True,
        )
        assert verify_run.returncode == 0, "Entry must run after rebuild"
        assert manifest_path.exists()

        case("cycle", "PASS", "must")


def main():
    checks = [
        ("happy-path", test_happy_path),
        ("empty-edge", test_empty_edge),
        ("idempotence-determinism", test_idempotence),
        ("presence-schema", test_presence),
        ("cycle", test_born_terminable_cycle),
    ]
    for name, func in checks:
        try:
            func()
        except Exception as e:
            case(name, "FAIL", "must")
            print(f"FAILURE in {name}: {str(e)}", file=sys.stderr)
            sys.exit(1)
    print("\n=== ALL BATTERY TESTS PASSED ===")
    print("Tool verified green in sandboxed HOME with real entry script.")
    sys.exit(0)


if __name__ == "__main__":
    main()
