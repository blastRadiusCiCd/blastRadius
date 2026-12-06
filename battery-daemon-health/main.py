import sys
import json
import hashlib
from pathlib import Path
import tempfile
import shutil
import subprocess
import os

def main():
    battery_dir = Path(__file__).resolve().parent
    staged = battery_dir / "staged-daemon-health"
    tool_path = staged / "daemon_health.py"

    if not tool_path.exists():
        print("FAIL: staged tool daemon_health.py is missing from staged-daemon-health/")
        sys.exit(1)

    record_path = staged / "tool-record.json"
    with open(record_path) as f:
        tool_record = json.load(f)

    if "pin" not in tool_record or "tool_id" not in tool_record:
        print("FAIL: tool-record.json missing pin or tool_id")
        sys.exit(1)

    with open(tool_path, "rb") as f:
        computed_sha = hashlib.sha256(f.read()).hexdigest()

    manifest_data = {
        "source_host": "ymfm",
        "canonical_tree": "daemon-health",
        "tool_record_pin": tool_record["pin"],
        "computed_sha256": computed_sha,
        "verified_at": "2026-12-03T07:00:00Z"
    }

    with open(staged / "STAGING-MANIFEST.json", "w") as f:
        json.dump(manifest_data, f, indent=2)

    print("STAGING MANIFEST:")
    print("source_host=ymfm")
    print("canonical_tree=daemon-health")
    print(f"tool_record_pin={tool_record['pin']}")
    print(f"computed_sha256={computed_sha}")

    with tempfile.TemporaryDirectory() as tmp_root:
        sandbox_base = Path(tmp_root)
        home_dir = sandbox_base / "home"
        home_dir.mkdir()
        ws_dir = home_dir / "workspace"
        ws_dir.mkdir()
        shop_dir = ws_dir / "toolshop"
        shop_dir.mkdir()
        sandbox_dir = shop_dir / "daemon-health"
        shutil.copytree(staged, sandbox_dir, dirs_exist_ok=True)

        sandbox_tool = sandbox_dir / "daemon_health.py"
        fixture_dir = sandbox_dir / "fixture-20261203"

        cmd = [
            sys.executable,
            str(sandbox_tool),
            "--fixture",
            str(fixture_dir),
            "--now",
            "2026-12-03T07:00:00Z"
        ]

        env = dict(os.environ)
        env["HOME"] = str(home_dir)

        result = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=sandbox_dir)
        stdout = result.stdout

        print("daemon_health output:")
        print(stdout)

        if result.returncode != 0 or "BROKEN dispatcher" not in stdout:
            print("real_behaviour_clean: FAIL")
            sys.exit(1)

        print("real_behaviour_clean: PASS")
        sys.exit(0)

if __name__ == "__main__":
    main()
