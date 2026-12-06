import subprocess
import json
import os
import tempfile
import sys

def run_register(request, env):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(request, f)
        req_path = f.name
    try:
        cmd = ["python3", "register_file.py", req_path]
        result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=10)
        try:
            return json.loads(result.stdout.strip())
        except Exception:
            return {"outcome": "ERROR", "raw": result.stdout.strip(), "stderr": result.stderr.strip()}
    finally:
        try:
            os.unlink(req_path)
        except Exception:
            pass

def main():
    cases = [
        ("write_bit1", {
            "action": "register_file",
            "file": {"path": "phone:descriptive.txt", "description": "readable bit 1 test file", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-001",
            "filing_id": "B001"
        }, "WRITTEN"),
        ("write_bit0", {
            "action": "register_file",
            "file": {"path": "phone:FILE:00000006", "description": "readable bit 0 key-named file", "readable": 0, "origin": "battery"},
            "cites_episode": "BATTERY-002",
            "filing_id": "B002"
        }, "WRITTEN"),
        ("bit0_descriptive_refused", {
            "action": "register_file",
            "file": {"path": "phone:descriptive.txt", "description": "should refuse bit 0 descriptive name", "readable": 0, "origin": "battery"},
            "cites_episode": "BATTERY-003",
            "filing_id": "B003"
        }, "REFUSED"),
        ("bit1_keynamed_refused", {
            "action": "register_file",
            "file": {"path": "phone:FILE:00000008", "description": "should refuse bit 1 with key name", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-004",
            "filing_id": "B004"
        }, "REFUSED"),
        ("nonexistent_refused", {
            "action": "register_file",
            "file": {"path": "phone:does-not-exist.txt", "description": "nonexistent file", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-005",
            "filing_id": "B005"
        }, "REFUSED"),
        ("already", {
            "action": "register_file",
            "file": {"path": "phone:already.txt", "description": "already test file", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-SETUP",
            "filing_id": "B000"
        }, "ALREADY"),
        ("diff_desc_refused", {
            "action": "register_file",
            "file": {"path": "phone:already.txt", "description": "different description must refuse", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-007",
            "filing_id": "B007"
        }, "REFUSED"),
        ("skips_retired", {
            "action": "register_file",
            "file": {"path": "phone:skips.txt", "description": "allocation after retired row", "readable": 1, "origin": "battery"},
            "cites_episode": "BATTERY-008",
            "filing_id": "B008"
        }, "WRITTEN"),
        ("envelope_refused", {
            "action": "register_file",
            "file": {"path": "phone:test.txt", "description": "missing envelope fields", "readable": 1, "origin": "battery"}
        }, "REFUSED")
    ]

    all_passed = True
    for name, req, expected in cases:
        with tempfile.TemporaryDirectory() as tmp:
            index_system_dir = os.path.join(tmp, "indexes", "system")
            os.makedirs(index_system_dir)
            acl_path = os.path.join(index_system_dir, "file-index.acl")
            with open(acl_path, "w") as f:
                f.write("FILE:00000001 | phone:seed-desc.txt | seed descriptive | 1 | 0 | ACTIVE | seed via the-wrench-file-registration | 2026-12-06T00:00:00Z\n")
                f.write("FILE:00000005 | phone:seed-retired.txt | seed retired | 1 | 1 | RETIRED | seed via the-wrench-file-registration | 2026-12-06T00:00:00Z\n")

            file_root = os.path.join(tmp, "file_root")
            os.makedirs(file_root)
            test_files = {
                "descriptive.txt": "content",
                "FILE:00000006": "content",
                "FILE:00000008": "content",
                "already.txt": "content",
                "skips.txt": "content"
            }
            for fname, content in test_files.items():
                with open(os.path.join(file_root, fname), "w") as f:
                    f.write(content)

            env = dict(os.environ)
            env["WRENCH_INDEX_DIR"] = index_system_dir
            env["FILE_REG_ROOT"] = file_root

            if name in ("already", "diff_desc_refused"):
                setup_req = {
                    "action": "register_file",
                    "file": {"path": "phone:already.txt", "description": "already test file", "readable": 1, "origin": "battery"},
                    "cites_episode": "BATTERY-SETUP",
                    "filing_id": "B000"
                }
                run_register(setup_req, env)

            outcome = run_register(req, env)
            actual = outcome.get("outcome") if isinstance(outcome, dict) else "ERROR"
            key_ok = True
            if name == "skips_retired" and isinstance(outcome, dict) and outcome.get("key"):
                key_ok = outcome.get("key") == "FILE:00000006"
            if actual == expected and key_ok:
                print(f"CASE {name} PASS must")
            else:
                print(f"CASE {name} FAIL must")
                all_passed = False
    sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    main()
