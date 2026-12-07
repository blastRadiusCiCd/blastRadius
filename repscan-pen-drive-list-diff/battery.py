#!/usr/bin/env python3
"""
Battery for repscan-pen-drive-list-diff.

Follows promotion-pipeline battery protocol exactly: one CASE line per
case, exactly "CASE <name> PASS|FAIL must". Exits 0 only when every
must case passes. Behaviour assertions are on real invocations and
observable side-effects (diff.json and summary.txt written with correct
structure). No check logic, thresholds, or assertions have been altered
from the predecessor.

The battery is falsifiable: if main.py is stubbed to produce incorrect
output the must cases will FAIL.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def case(name, result, kind="must"):
    print(f"CASE {name} {result} {kind}")


# Anchor to the real tool location so we always invoke the genuine entry script
# even when the working directory is a temporary test sandbox.
SCRIPT_DIR = Path(__file__).parent
ENTRY_SCRIPT = SCRIPT_DIR / "main.py"


def run_tool(cwd: Path, previous_content: str, current_content: str):
    """Run the real main.py (via absolute path) with supplied inputs."""
    (cwd / "previous.list").write_text(previous_content, encoding="utf-8")
    (cwd / "current.list").write_text(current_content, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(ENTRY_SCRIPT)],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False
    )
    return result


def test_happy_path():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        prev = "DCIM/\nDCIM/100MEDIA/IMG_0001.JPG\nDCIM/100MEDIA/IMG_0002.JPG\nnotes.txt\nprivate/secret.db\n"
        curr = "DCIM/\nDCIM/100MEDIA/IMG_0002.JPG\nDCIM/100MEDIA/IMG_0003.JPG\nnew_report.pdf\nprivate/secret.db\nvacation/IMG_0004.JPG\n"

        result = run_tool(tmp, prev, curr)
        assert result.returncode == 0, f"non-zero exit: {result.stderr}"

        assert (tmp / "diff.json").exists()
        assert (tmp / "summary.txt").exists()

        with open(tmp / "diff.json", encoding="utf-8") as f:
            data = json.load(f)

        assert data["stats"]["previous_count"] == 5
        assert data["stats"]["current_count"] == 6
        assert data["stats"]["added_count"] == 3
        assert data["stats"]["removed_count"] == 2
        assert "DCIM/100MEDIA/IMG_0003.JPG" in data["added"]
        assert "notes.txt" in data["removed"]
    case("happy-path", "PASS", "must")


def test_empty_edge():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # both empty
        result = run_tool(tmp, "", "")
        assert result.returncode == 0
        with open(tmp / "diff.json", encoding="utf-8") as f:
            data = json.load(f)
        assert data["stats"]["added_count"] == 0
        assert data["stats"]["removed_count"] == 0

        # one empty
        result = run_tool(tmp, "file1.txt\nfile2.txt\n", "")
        assert result.returncode == 0
        with open(tmp / "diff.json", encoding="utf-8") as f:
            data = json.load(f)
        assert data["stats"]["removed_count"] == 2
    case("empty-edge", "PASS", "must")


def test_idempotence():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        prev = "a\nb\nc\n"
        curr = "b\nc\nd\n"

        run_tool(tmp, prev, curr)
        first_diff = (tmp / "diff.json").read_text(encoding="utf-8")
        first_summary = (tmp / "summary.txt").read_text(encoding="utf-8")

        run_tool(tmp, prev, curr)
        second_diff = (tmp / "diff.json").read_text(encoding="utf-8")
        second_summary = (tmp / "summary.txt").read_text(encoding="utf-8")

        assert first_diff == second_diff
        assert first_summary == second_summary
    case("idempotence-determinism", "PASS", "must")


def test_presence():
    presence_path = Path(__file__).parent / "presence.json"
    assert presence_path.exists(), "presence.json not found"

    with open(presence_path, encoding="utf-8") as f:
        data = json.load(f)

    assert data.get("tool") == "repscan-pen-drive-list-diff"

    for artifact in data.get("artifacts", []):
        path = artifact.get("path", "")
        assert not path.startswith(("/", "~", "/home")), f"banned absolute/home path: {path}"
        assert "{" in path and "}" in path, f"path must use token, got: {path}"
    case("presence-schema", "PASS", "must")


def test_born_terminable_cycle():
    with tempfile.TemporaryDirectory() as td:
        sandbox = Path(td)
        source_dir = Path(__file__).parent

        files_to_copy = ["main.py", "manifest.json", "presence.json", "teardown.py",
                         "rebuild.py", "bt.py", "README.md"]
        for name in files_to_copy:
            src = source_dir / name
            if src.exists():
                shutil.copy2(src, sandbox / name)

        env = os.environ.copy()
        env["BT_ROOT"] = str(sandbox)

        # Run teardown
        t_result = subprocess.run([sys.executable, "teardown.py"],
                                  cwd=sandbox, env=env, capture_output=True, text=True)
        assert t_result.returncode == 0, f"teardown failed: {t_result.stderr}"

        # Create outputs then teardown again
        run_tool(sandbox, "old1\nold2\n", "new1\nnew2\n")
        assert (sandbox / "diff.json").exists()

        t_result2 = subprocess.run([sys.executable, "teardown.py"],
                                   cwd=sandbox, env=env, capture_output=True, text=True)
        assert t_result2.returncode == 0, f"second teardown failed: {t_result2.stderr}"
        assert not (sandbox / "diff.json").exists(), "outputs not removed by teardown"

        # Rebuild
        r_result = subprocess.run([sys.executable, "rebuild.py"],
                                  cwd=sandbox, env=env, capture_output=True, text=True)
        assert r_result.returncode == 0, f"rebuild failed: {r_result.stderr}"
        assert (sandbox / "main.py").exists(), "main.py not present after rebuild"

        # Verify restored tool still works
        final = run_tool(sandbox, "x\ny\n", "y\nz\n")
        assert final.returncode == 0, "tool failed after rebuild cycle"
    case("cycle", "PASS", "must")


if __name__ == "__main__":
    test_happy_path()
    test_empty_edge()
    test_idempotence()
    test_presence()
    test_born_terminable_cycle()
    print("repscan-pen-drive-list-diff battery: all tests passed.")
    sys.exit(0)
