#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

def main():
    tree_dir = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged_tool = tree_dir / "staged" / "log_registrar.py"
        tool_copy = tmp / "log_registrar.py"
        shutil.copy2(staged_tool, tool_copy)

        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True, exist_ok=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["LOG_INDEX_DIR"] = str(index_dir)
        env["LOG_REGISTRAR_DIR"] = str(tool_dir)

        # shape_register first
        shape_req = {
            "action": "shape_register",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "disc": "battery-test-shape",
            "filing_id": "BATTERY-TEST-20261206",
            "cites": "G-14f fr4 verification"
        }
        req_path = tmp / "shape_req.json"
        req_path.write_text(json.dumps(shape_req))

        r = subprocess.run(
            [sys.executable, str(tool_copy), str(req_path)],
            env=env, capture_output=True, text=True, timeout=20
        )
        if r.returncode != 0:
            print("shape_register failed")
            sys.exit(1)
        outcome = json.loads(r.stdout.strip().splitlines()[-1])
        if outcome.get("outcome") != "WRITTEN":
            print("shape_register not WRITTEN")
            sys.exit(1)
        shape_id = outcome["shape_id"]

        # register one log
        log_req = {
            "action": "register",
            "name": "battery-test-log",
            "view": "test",
            "writer": "CMP:00000001",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "path": "/tmp/battery-test.log",
            "disc": "battery test log",
            "shape_id": shape_id,
            "filing_id": "BATTERY-TEST-20261206",
            "cites": "G-14f fr4 verification"
        }
        req_path = tmp / "log_req.json"
        req_path.write_text(json.dumps(log_req))

        r = subprocess.run(
            [sys.executable, str(tool_copy), str(req_path)],
            env=env, capture_output=True, text=True, timeout=20
        )
        if r.returncode != 0:
            print("register failed")
            sys.exit(1)
        outcome = json.loads(r.stdout.strip().splitlines()[-1])
        if outcome.get("outcome") != "WRITTEN" or outcome.get("log_id") != "LOG:00000001":
            print("unexpected register outcome")
            sys.exit(1)

        print("LOG:00000001 registered and verified by battery-log-registrar")
    sys.exit(0)

if __name__ == "__main__":
    main()
