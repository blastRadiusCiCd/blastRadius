#!/usr/bin/env python3
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_FILE = HERE / "presence-artifacts.json"

def run_tool(args=None):
    cmd = ["python3", "main.py"]
    if args:
        cmd.extend(args)
    try:
        result = subprocess.run(
            cmd,
            cwd=HERE,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout + result.stderr, result.returncode
    except Exception as e:
        return False, str(e), -1

def snapshot():
    if OUT_FILE.exists():
        return OUT_FILE.read_bytes()
    return None

def restore(snap):
    if snap is not None:
        OUT_FILE.write_bytes(snap)
    elif OUT_FILE.exists():
        OUT_FILE.unlink()

def main():
    original_snap = snapshot()
    fixture_paths = ["overrides-replace.json", "overrides-append.json", "overrides-invalid.json"]
    try:
        # CASE tool_invokable
        success, _, _ = run_tool()
        if not success:
            print("CASE tool_invokable FAIL must")
            return 1
        print("CASE tool_invokable PASS must")

        # CASE output_file_written
        if not OUT_FILE.exists():
            print("CASE output_file_written FAIL must")
            return 1
        print("CASE output_file_written PASS must")

        content = OUT_FILE.read_text(encoding="utf-8")
        data = json.loads(content)
        arts = data.get("artifacts", [])

        # CASE default_base_set
        if (data.get("tool") == "grok-fix-artifact-overrides" and
                len(arts) == 3 and
                arts[0].get("id") == "tool-tree" and
                arts[1].get("id") == "registry-entry" and
                arts[2].get("id") == "home-projection"):
            print("CASE default_base_set PASS must")
        else:
            print("CASE default_base_set FAIL must")
            return 1

        # CASE override_replaces_by_id
        replace_art = {
            "id": "home-projection",
            "kind": "directory",
            "path": "{home}/workspace/toolshop/grok-fix-artifact-overrides",
            "own": False,
            "teardown": "leave-inert",
            "rebuild": {"method": "payload"},
            "state_class": "rides_along",
            "note": "custom sterile projection note"
        }
        fix1 = HERE / "overrides-replace.json"
        fix1.write_text(json.dumps([replace_art], indent=2), encoding="utf-8")
        success, _, _ = run_tool(["overrides-replace.json"])
        if not success or not OUT_FILE.exists():
            print("CASE override_replaces_by_id FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        arts = data.get("artifacts", [])
        home_note = next((a.get("note", "") for a in arts if a.get("id") == "home-projection"), "")
        if len(arts) == 3 and home_note == "custom sterile projection note":
            print("CASE override_replaces_by_id PASS must")
        else:
            print("CASE override_replaces_by_id FAIL must")
            return 1

        # CASE override_appends_new
        new_art = {
            "id": "custom-output",
            "kind": "file",
            "path": "{toolshop}/grok-fix-artifact-overrides/custom.json",
            "own": True,
            "teardown": "archive",
            "archive_to": "{asn}/fleet/archive/custom.json",
            "rebuild": {"method": "recreate"},
            "state_class": "archive_only",
            "note": "custom output — output the tool writes at runtime"
        }
        fix2 = HERE / "overrides-append.json"
        fix2.write_text(json.dumps([new_art], indent=2), encoding="utf-8")
        success, _, _ = run_tool(["overrides-append.json"])
        if not success or not OUT_FILE.exists():
            print("CASE override_appends_new FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        arts = data.get("artifacts", [])
        if len(arts) == 4 and arts[-1].get("id") == "custom-output":
            print("CASE override_appends_new PASS must")
        else:
            print("CASE override_appends_new FAIL must")
            return 1

        # CASE invalid_override_rejected
        invalid_art = [{
            "id": "bad",
            "kind": "not-a-kind",
            "path": "{toolshop}/bad",
            "own": True,
            "teardown": "remove",
            "rebuild": {"method": "payload"},
            "state_class": "disposable",
            "note": "bad note"
        }]
        fix3 = HERE / "overrides-invalid.json"
        fix3.write_text(json.dumps(invalid_art, indent=2), encoding="utf-8")
        success, _, rc = run_tool(["overrides-invalid.json"])
        if success or rc == 0:
            print("CASE invalid_override_rejected FAIL must")
            return 1
        print("CASE invalid_override_rejected PASS must")

        print("CASE battery_protocol PASS must")
        return 0
    finally:
        restore(original_snap)
        for name in fixture_paths:
            p = HERE / name
            if p.exists():
                p.unlink()

if __name__ == "__main__":
    sys.exit(main())
