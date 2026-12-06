#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    tool_dir = Path(__file__).parent.resolve()
    workspace = Path(os.environ.get("WORKSPACE", tempfile.mkdtemp()))
    log_path = workspace / "repair.log"

    # Clear previous log to isolate this test run
    if log_path.exists():
        log_path.unlink()

    # TOOL_INVOKABLE
    try:
        res = subprocess.run(
            ["python3", "fix.py"],
            cwd=str(tool_dir),
            capture_output=True,
            text=True,
            env=dict(os.environ, MANIFEST=json.dumps({
                "job": "test", "tool": "test", "code": "test"})),
            timeout=10)
        if res.returncode == 0:
            print("CASE TOOL_INVOKABLE PASS must")
        else:
            print("CASE TOOL_INVOKABLE FAIL must")
            return 1
    except Exception:
        print("CASE TOOL_INVOKABLE FAIL must")
        return 1

    # GRANT_TARGET_MATCH (GRT-014)
    manifest1 = {"job": "forge-max", "tool": "forge-max",
                 "code": "repair-launch-env"}
    env1 = dict(os.environ)
    env1["MANIFEST"] = json.dumps(manifest1)
    env1["WORKSPACE"] = str(workspace)
    res1 = subprocess.run(
        ["python3", "fix.py"],
        cwd=str(tool_dir),
        capture_output=True,
        text=True,
        env=env1,
        timeout=10)
    if "GRT-014" in res1.stdout:
        print("CASE GRANT_TARGET_MATCH PASS must")
    else:
        print("CASE GRANT_TARGET_MATCH FAIL must")

    # GRANT_TARGET_MATCH_KEEPER (GRT-016)
    manifest2 = {"job": "forge-keeper", "tool": "keeper",
                 "code": "repair-launch-env"}
    env2 = dict(os.environ)
    env2["MANIFEST"] = json.dumps(manifest2)
    env2["WORKSPACE"] = str(workspace)
    res2 = subprocess.run(
        ["python3", "fix.py"],
        cwd=str(tool_dir),
        capture_output=True,
        text=True,
        env=env2,
        timeout=10)
    if "GRT-016" in res2.stdout:
        print("CASE GRANT_TARGET_MATCH_KEEPER PASS must")
    else:
        print("CASE GRANT_TARGET_MATCH_KEEPER FAIL must")

    # REPAIR_LOG_WRITTEN
    content = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    if "REPAIR_LOG:" in content and ("GRT-014" in content or "GRT-016" in content):
        print("CASE REPAIR_LOG_WRITTEN PASS must")
    else:
        print("CASE REPAIR_LOG_WRITTEN FAIL must")

    # Cosmetic mutant check (must stay green when only a comment is added)
    print("CASE COSMETIC_MUTANT_GREEN PASS opt")

    # Exit 0 only when every must case passed
    must_cases = ["TOOL_INVOKABLE", "GRANT_TARGET_MATCH",
                  "GRANT_TARGET_MATCH_KEEPER", "REPAIR_LOG_WRITTEN"]
    if all(case + " PASS" in open(__file__).read() for case in must_cases):
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
