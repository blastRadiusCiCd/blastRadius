#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

def run_case(name, func):
    try:
        func()
        print(f"CASE {name} PASS must")
        return True
    except Exception as e:
        print(f"CASE {name} FAIL must")
        print(f"DETAIL {name}: {str(e)}")
        return False

def perform_exercise(tmp_str):
    tree_dir = Path(__file__).resolve().parent
    sandbox = Path(tmp_str)
    toolshop = sandbox / "toolshop"
    guardian_dir = toolshop / "guardian"
    guardian_dir.mkdir(parents=True)
    carried = tree_dir / "staged" / "guardian.sh"
    guardian_sh = guardian_dir / "guardian.sh"
    shutil.copy2(carried, guardian_sh)
    guardian_sh.chmod(0o755)
    content = guardian_sh.read_text(encoding="utf-8")
    content = content.replace("WS=/home/blast-radius/workspace", f"WS={sandbox}")
    guardian_sh.write_text(content, encoding="utf-8")
    invocation_log = sandbox / "invocations.log"
    guard_specs = [
        ("dispatcher", "dispatcher-guard.sh"),
        ("conveyor", "scaler-guard.sh"),
        ("flare", "flare-guard.sh"),
        ("journalist", "journalist-guard.sh"),
        ("dispatcher", "graph-writer-guard.sh"),
        ("dispatcher", "seat-feed-guard.sh"),
    ]
    for subdir, script in guard_specs:
        guard_dir = toolshop / subdir
        guard_dir.mkdir(parents=True, exist_ok=True)
        p = guard_dir / script
        p.write_text(f'#!/bin/bash\necho "{script}" >> "{invocation_log}"\n', encoding="utf-8")
        p.chmod(0o755)
    dh_dir = toolshop / "daemon-health"
    dh_dir.mkdir(parents=True, exist_ok=True)
    dh = dh_dir / "daemon_health.py"
    dh.write_text(f'''#!/usr/bin/env python3
with open("{invocation_log}", "a", encoding="utf-8") as f:
    f.write("daemon_health\\n")
''', encoding="utf-8")
    dh.chmod(0o755)
    env = os.environ.copy()
    env["HOME"] = str(sandbox)
    r = subprocess.run(
        ["bash", str(guardian_sh), "--once"],
        cwd=str(sandbox),
        env=env,
        capture_output=True,
        text=True
    )
    log_path = guardian_dir / "guardian.log"
    return r, log_path, invocation_log

def case_staged_integrity():
    tree_dir = Path(__file__).resolve().parent
    with open(tree_dir / "staging-manifest.json", encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("tool_record_pin") != "TOOL:00000007@2:b13f3fb36b98a29c":
        raise AssertionError("tool_record_pin mismatch")
    if manifest.get("source_host") != "ymfm":
        raise AssertionError("source_host mismatch")
    prod = tree_dir / "staged" / "guardian.sh"
    if sha256(prod.read_bytes()).hexdigest() != manifest.get("sha256"):
        raise AssertionError("sha256 mismatch")

def case_cycle_log_shape_a():
    with tempfile.TemporaryDirectory() as tmp_str:
        r, log_path, _ = perform_exercise(tmp_str)
        if r.returncode != 0:
            raise AssertionError(f"non-zero exit {r.returncode}")
        if not log_path.exists():
            raise AssertionError("guardian.log missing")
        content = log_path.read_text()
        if not re.search(r"ts=.*hash=[0-9a-f]{16}.*entity=guardian.*action=cycle.*status=ok", content):
            raise AssertionError("shape-A cycle line not present")

def case_guards_invoked():
    with tempfile.TemporaryDirectory() as tmp_str:
        _, _, inv_path = perform_exercise(tmp_str)
        if not inv_path.exists():
            raise AssertionError("invocations.log missing")
        content = inv_path.read_text()
        required = ["dispatcher-guard.sh", "scaler-guard.sh", "flare-guard.sh", "journalist-guard.sh", "graph-writer-guard.sh", "seat-feed-guard.sh"]
        for g in required:
            if g not in content:
                raise AssertionError(f"missing guard invocation: {g}")

def case_daemon_health_invoked():
    with tempfile.TemporaryDirectory() as tmp_str:
        _, _, inv_path = perform_exercise(tmp_str)
        content = inv_path.read_text()
        if "daemon_health" not in content:
            raise AssertionError("daemon_health stub not invoked")

def case_sandbox_isolation():
    tree_dir = Path(__file__).resolve().parent
    def snapshot():
        return {str(p.relative_to(tree_dir)) for p in tree_dir.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    before = snapshot()
    with tempfile.TemporaryDirectory() as td_str:
        home = Path(td_str)
        env = os.environ.copy()
        env["HOME"] = str(home)
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir),
            env=env,
            capture_output=True,
            text=True
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed under isolated HOME")
        written_logs = list(home.rglob("*.log")) + list(home.rglob("*invocations*"))
        if written_logs:
            raise AssertionError("writes detected outside sandbox")
    after = snapshot()
    if before != after:
        raise AssertionError("tree was modified")

def case_hygiene_no_inbox_fixtures():
    with tempfile.TemporaryDirectory() as td_str:
        home = Path(td_str)
        (home / "workspace" / "toolshop" / "journalist" / "inbox").mkdir(parents=True, exist_ok=True)
        (home / "INPUT").mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        env["HOME"] = str(home)
        tree_dir = Path(__file__).resolve().parent
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir),
            env=env,
            capture_output=True,
            text=True
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed in hygiene test")
        inbox = home / "workspace" / "toolshop" / "journalist" / "inbox"
        input_dir = home / "INPUT"
        if any(inbox.iterdir()) or any(input_dir.iterdir()):
            raise AssertionError("fixture files written into inbox path")

def run_all():
    cases = [
        ("staged_integrity", case_staged_integrity),
        ("cycle_log_shape_a", case_cycle_log_shape_a),
        ("guards_invoked", case_guards_invoked),
        ("daemon_health_invoked", case_daemon_health_invoked),
        ("sandbox_isolation", case_sandbox_isolation),
        ("hygiene_no_inbox_fixtures", case_hygiene_no_inbox_fixtures),
    ]
    all_passed = True
    for name, func in cases:
        if not run_case(name, func):
            all_passed = False
    if all_passed:
        print("ALL CASES PASS")
    sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    run_all()
