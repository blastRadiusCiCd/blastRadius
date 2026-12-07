#!/usr/bin/env python3
"""
Battery test for repscan-flare-chunks-call.

Exercises the tool's real behaviour with representative inputs
matching the production call shape (fingerprint ba7dcca94c61a5cb).
"""
import subprocess
import json
import tempfile
import shutil
import os
import sys
from pathlib import Path


def case(name, result, kind="must"):
    print(f"CASE {name} {result} {kind}")


def run_with_input(entry_path: Path, payload: dict) -> dict:
    """Run entry.py with JSON input via subprocess."""
    result = subprocess.run(
        [sys.executable, str(entry_path)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True
    )
    return json.loads(result.stdout)


def test_happy_path(tool_dir: Path) -> None:
    """Happy path: valid input produces documented deterministic output."""
    payload = {
        "kind": "flare-activity",
        "subject": "flare-chunks-call",
        "fingerprint": "ba7dcca94c61a5cb",
        "call_id": "fc-74829103",
        "chunks": [
            {"id": "chunk-1", "size": 2048},
            {"id": "chunk-2", "size": 8192}
        ],
        "cache_hit": True
    }
    output = run_with_input(tool_dir / "entry.py", payload)
    assert output.get("success") is True
    assert output.get("chunk_count") == 2
    assert output.get("total_bytes") == 10240
    assert output.get("action") == "cached"
    assert output.get("tool") == "repscan-flare-chunks-call"
    print("✓ happy path passed")


def test_edge_cases(tool_dir: Path) -> None:
    """Empty/edge input: handled deterministically, no traceback."""
    cases = [
        ({}, "unknown"),
        ({"subject": "flare-chunks-call"}, "unknown"),
        ({"subject": "other"}, "other")
    ]
    for payload, expected_call_id in cases:
        output = run_with_input(tool_dir / "entry.py", payload)
        if "error" in output:
            assert "subject" in str(output.get("error", "")).lower() or "json" in str(output.get("error", "")).lower()
        else:
            assert output.get("call_id") == expected_call_id or output.get("call_id") == "unknown"
    print("✓ edge cases passed")


def test_idempotence(tool_dir: Path) -> None:
    """Idempotence/determinism: same input twice produces identical output."""
    payload = {
        "subject": "flare-chunks-call",
        "call_id": "fc-deterministic-001",
        "chunks": [{"id": "c1", "size": 4096}],
        "fingerprint": "ba7dcca94c61a5cb"
    }
    out1 = run_with_input(tool_dir / "entry.py", payload)
    out2 = run_with_input(tool_dir / "entry.py", payload)
    assert out1 == out2
    print("✓ idempotence passed")


def test_presence(tool_dir: Path) -> None:
    """Presence check: parses correctly and uses only tokens."""
    presence_path = tool_dir / "presence.json"
    data = json.loads(presence_path.read_text())
    assert data.get("tool") == "repscan-flare-chunks-call"
    for artifact in data.get("artifacts", []):
        p = artifact.get("path", "")
        assert "{" in p and "}" in p, f"Path must use token: {p}"
        assert "/home/" not in p and "~/" not in p and "Path.home" not in p
    print("✓ presence check passed")


def test_born_terminable_cycle(tool_dir: Path) -> None:
    """Born-terminable cycle: teardown then rebuild restores functionality."""
    with tempfile.TemporaryDirectory() as tmp_root:
        sandbox = Path(tmp_root) / "repscan-flare-chunks-call"
        shutil.copytree(tool_dir, sandbox)
        env = os.environ.copy()
        env["BT_ROOT"] = str(sandbox)

        # Run teardown
        subprocess.run(
            [sys.executable, str(sandbox / "teardown.py")],
            cwd=sandbox,
            env=env,
            capture_output=True,
            check=True
        )

        # Run rebuild
        subprocess.run(
            [sys.executable, str(sandbox / "rebuild.py")],
            cwd=sandbox,
            env=env,
            capture_output=True,
            check=True
        )

        # Verify entry still works
        test_payload = {
            "subject": "flare-chunks-call",
            "call_id": "fc-rebuild-verify",
            "chunks": [{"size": 1234}]
        }
        output = run_with_input(sandbox / "entry.py", test_payload)
        assert output.get("success") is True
        assert output.get("chunk_count") == 1
        print("✓ born-terminable cycle passed")


def run_battery() -> None:
    """Execute all battery cases against real entry script."""
    tool_dir = Path(__file__).resolve().parent
    for test_func, case_name in [
        (test_happy_path, "happy-path"),
        (test_edge_cases, "empty-edge"),
        (test_idempotence, "idempotence"),
        (test_presence, "presence-schema"),
        (test_born_terminable_cycle, "cycle"),
    ]:
        try:
            test_func(tool_dir)
            case(case_name, "PASS", "must")
        except Exception as e:
            case(case_name, "FAIL", "must")
            print(f"FAILURE in {case_name}: {str(e)}", file=sys.stderr)
            sys.exit(1)
    print("\nBattery passed: repscan-flare-chunks-call behaves as designed.")
    sys.exit(0)


if __name__ == "__main__":
    run_battery()
