#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

def run_exercise():
    tree_dir = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp_str:
        sandbox = Path(tmp_str)
        toolshop = sandbox / "toolshop"
        guardian_dir = toolshop / "guardian"
        guardian_dir.mkdir(parents=True)

        carried = tree_dir / "staged" / "guardian.sh"
        guardian_path = guardian_dir / "guardian.sh"
        shutil.copy2(carried, guardian_path)
        guardian_path.chmod(0o755)

        content = guardian_path.read_text(encoding="utf-8")
        content = content.replace("WS=/home/blast-radius/workspace", f"WS={sandbox}")
        guardian_path.write_text(content, encoding="utf-8")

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
            guard_path = guard_dir / script
            stub = f'''#!/bin/bash
echo "{script}" >> "{invocation_log}"
'''
            guard_path.write_text(stub, encoding="utf-8")
            guard_path.chmod(0o755)

        dh_dir = toolshop / "daemon-health"
        dh_dir.mkdir(parents=True, exist_ok=True)
        dh_path = dh_dir / "daemon_health.py"
        dh_stub = f'''#!/usr/bin/env python3
with open("{invocation_log}", "a", encoding="utf-8") as f:
    f.write("daemon_health\\n")
'''
        dh_path.write_text(dh_stub, encoding="utf-8")
        dh_path.chmod(0o755)

        env = os.environ.copy()
        env["HOME"] = str(sandbox)
        result = subprocess.run(
            ["bash", str(guardian_path), "--once"],
            cwd=str(sandbox),
            env=env,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print("ERROR: guardian exited non-zero")
            sys.exit(1)

        log_path = guardian_dir / "guardian.log"
        if log_path.exists():
            print("=== GUARDIAN LOG ===")
            print(log_path.read_text())
            print("=== END LOG ===")
        if invocation_log.exists():
            print("INVOCATIONS:")
            print(invocation_log.read_text())
        print("battery-guardian main exercise completed successfully with shape A cycle")
    return 0

if __name__ == "__main__":
    sys.exit(run_exercise())
