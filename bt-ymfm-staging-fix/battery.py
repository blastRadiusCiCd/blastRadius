#!/usr/bin/env python3
"""Battery for bt-ymfm-staging-fix. Exercises the four required cases
by driving the included main.py (manifest entry delegating to bt.py)
on fixture candidates. Uses BT_YMFM_DOOR for deterministic fake-door
tests. Prints exact protocol lines. Never uses banned Path.home/
expanduser patterns."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MAIN_PY = Path(__file__).parent / "main.py"

FAKE_CONTENT = b'#!/bin/sh\necho "guardian test ok"\n'
FAKE_SHA = hashlib.sha256(FAKE_CONTENT).hexdigest()


def write_fixture(base, name, presence, manifest=None, battery_text=None):
    tdir = base / name
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / "presence.json").write_text(json.dumps(presence, indent=2))
    (tdir / "main.py").write_text('print("ok")')
    (tdir / "teardown.py").write_text('import sys; sys.exit(0)')
    (tdir / "rebuild.py").write_text('import sys; sys.exit(0)')
    if manifest:
        (tdir / "staging-manifest.json").write_text(json.dumps(manifest, indent=2))
    bat = battery_text or 'print("CASE fixture_battery PASS must")'
    (tdir / "battery.py").write_text(bat)
    return tdir


def create_fake_door(base):
    door = base / "fake-ymfm-door.py"
    door.write_text(f"""#!/usr/bin/env python3
import sys
sys.stdout.buffer.write({FAKE_CONTENT!r})
""")
    door.chmod(0o755)
    return str(door)


def run_cycle(fixture_dir, extra_env=None):
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    r = subprocess.run([sys.executable, str(MAIN_PY), "cycle", str(fixture_dir),
                        "--name", fixture_dir.name],
                       env=env, capture_output=True, text=True, timeout=30)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"ok": False, "raw": r.stdout + r.stderr}


def case_local_shared_entry_still_stages():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fixture_home = base / "home"
        fixture_home.mkdir()
        shared_file = fixture_home / "workspace" / "toolshop" / "SHARED-FIXTURE.txt"
        shared_file.parent.mkdir(parents=True)
        shared_file.write_text("local-shared-content")
        pres = {
            "tool": "local-test", "version": 1,
            "inventory_classes": ["FleetToolPhoneHooks"],
            "artifacts": [{
                "id": "shared", "kind": "shared_entry",
                "path": "{toolshop}/SHARED-FIXTURE.txt",
                "own": False, "teardown": "leave-inert",
                "rebuild": {"method": "none"},
                "state_class": "rides_along"
            }]
        }
        fix = write_fixture(base, "local-test", pres)
        report = run_cycle(fix, {"HOME": str(fixture_home)})
        staged = report.get("staged_dependencies", [])
        if report.get("ok") and any(s.startswith("path:") for s in staged):
            print("CASE local_shared_entry_still_stages PASS must")
            return True
        print("CASE local_shared_entry_still_stages FAIL must")
        return False


def case_ymfm_absent_entry_stages_and_verifies():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        door = create_fake_door(base)
        manifest = {
            "tool": "guardian",
            "tool_record_pin": "TOOL:00000007@2:b13f3fb36b98a29c",
            "source_host": "ymfm",
            "source_path": "~/workspace/toolshop/guardian/guardian.sh",
            "staged_file": "guardian.sh",
            "sha256": FAKE_SHA
        }
        pres = {
            "tool": "ymfm-test", "version": 1,
            "inventory_classes": ["FleetToolPhoneHooks"],
            "artifacts": [{
                "id": "canonical", "kind": "shared_entry",
                "path": "{toolshop}/guardian/guardian.sh",
                "own": False, "teardown": "leave-inert",
                "rebuild": {"method": "none"},
                "state_class": "rides_along"
            }]
        }
        bat_text = f"""import os, sys, hashlib
from pathlib import Path
p = os.environ.get("GUARDIAN_SRC")
if p and Path(p).is_file() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == "{FAKE_SHA}":
    print("CASE ymfm_absent_entry_stages_and_verifies PASS must")
    sys.exit(0)
else:
    print("CASE ymfm_absent_entry_stages_and_verifies FAIL must")
    sys.exit(1)
"""
        fix = write_fixture(base, "ymfm-test", pres, manifest, bat_text)
        report = run_cycle(fix, {"BT_YMFM_DOOR": door})
        staged = report.get("staged_dependencies", [])
        if (report.get("ok") and
                any(s.startswith("ymfm-staged:") for s in staged) and
                report.get("battery_rebuilt", {}).get("rc") == 0):
            print("CASE ymfm_absent_entry_stages_and_verifies PASS must")
            return True
        print("CASE ymfm_absent_entry_stages_and_verifies FAIL must")
        return False


def case_ymfm_hash_mismatch_fails_loudly():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        door = create_fake_door(base)
        manifest = {
            "tool": "guardian",
            "tool_record_pin": "TOOL:00000007@2:b13f3fb36b98a29c",
            "source_host": "ymfm",
            "source_path": "~/workspace/toolshop/guardian/guardian.sh",
            "staged_file": "guardian.sh",
            "sha256": "0" * 64
        }
        pres = {
            "tool": "badhash-test", "version": 1,
            "inventory_classes": ["FleetToolPhoneHooks"],
            "artifacts": [{
                "id": "canonical", "kind": "shared_entry",
                "path": "{toolshop}/guardian/guardian.sh",
                "own": False, "teardown": "leave-inert",
                "rebuild": {"method": "none"},
                "state_class": "rides_along"
            }]
        }
        bat_text = f"""import os, sys, hashlib
from pathlib import Path
p = os.environ.get("GUARDIAN_SRC")
if p and Path(p).is_file() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == "{FAKE_SHA}":
    print("CASE ymfm_absent_entry_stages_and_verifies PASS must")
    sys.exit(0)
else:
    print("CASE ymfm_absent_entry_stages_and_verifies FAIL must")
    sys.exit(1)
"""
        fix = write_fixture(base, "badhash-test", pres, manifest, bat_text)
        report = run_cycle(fix, {"BT_YMFM_DOOR": door})
        staged = report.get("staged_dependencies", [])
        if (not report.get("ok") and
                any("staging-failure" in s.lower() or "sha256" in s.lower()
                    for s in staged)):
            print("CASE ymfm_hash_mismatch_fails_loudly PASS must")
            return True
        print("CASE ymfm_hash_mismatch_fails_loudly FAIL must")
        return False


def case_ymfm_no_manifest_keeps_absent_behaviour():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        pres = {
            "tool": "no-manifest-test", "version": 1,
            "inventory_classes": ["FleetToolPhoneHooks"],
            "artifacts": [{
                "id": "absent", "kind": "shared_entry",
                "path": "{toolshop}/guardian/guardian.sh",
                "own": False, "teardown": "leave-inert",
                "rebuild": {"method": "none"},
                "state_class": "rides_along"
            }]
        }
        fix = write_fixture(base, "no-manifest-test", pres)
        report = run_cycle(fix)
        staged = report.get("staged_dependencies", [])
        if (any(s.startswith("absent:") for s in staged) and
                report.get("ok") and
                not any(s.startswith("ymfm-staged:") for s in staged)):
            print("CASE ymfm_no_manifest_keeps_absent_behaviour PASS must")
            return True
        print("CASE ymfm_no_manifest_keeps_absent_behaviour FAIL must")
        return False


if __name__ == "__main__":
    passed = 0
    if case_local_shared_entry_still_stages():
        passed += 1
    if case_ymfm_absent_entry_stages_and_verifies():
        passed += 1
    if case_ymfm_hash_mismatch_fails_loudly():
        passed += 1
    if case_ymfm_no_manifest_keeps_absent_behaviour():
        passed += 1
    print(f"BATTERY_SUMMARY: {passed}/4 must cases passed")
    sys.exit(0 if passed == 4 else 1)
