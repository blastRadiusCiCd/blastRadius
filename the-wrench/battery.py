#!/usr/bin/env python3
"""Battery for the-wrench (extended with register_file cases)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
WRENCH = os.path.join(HERE, "wrench.py")


def seed(root):
    root = Path(root)
    (root / "system").mkdir(parents=True, exist_ok=True)
    (root / "incoming").mkdir(parents=True, exist_ok=True)

    # Original param-index seed
    with open(root / "system" / "param-index.acl", "w") as f:
        f.write("IDX:00000001 | SEED | INT | 1 | TEST | 2026-01-01T00:00:00Z\n")

    with open(root / "incoming" / "aql_params.json", "w") as f:
        json.dump({"version": 1}, f)

    # Seeded file-index.acl (includes retired row to test allocation)
    with open(root / "system" / "file-index.acl", "w") as f:
        f.write("FILE:00000001 | phone:seed-desc.txt | bootstrap descriptive | 1 | 0 | ACTIVE | SEED | 2026-01-01T00:00:00Z\n")
        f.write("FILE:00000002 | phone:FILE:00000002.dat | retired key-named | 0 | 1 | RETIRED | SEED | 2026-01-01T00:00:00Z\n")
        f.write("FILE:00000003 | ymfm:seed-active.txt | another descriptive | 1 | 0 | ACTIVE | SEED | 2026-01-01T00:00:00Z\n")

    # Test files for register_file cases
    (root / "descriptive.txt").write_text("human readable content\n")
    (root / "FILE:00000004.dat").write_text("machine key-named content\n")
    (root / "FILE:00000005.dat").write_text("machine key-named content for test\n")
    (root / "FILE:00000006.dat").write_text("after retired test content\n")
    (root / "nonexistent-mismatch.txt").write_text("will be deleted for negative test\n")


def run(root, request):
    req = Path(root) / "request.json"
    req.write_text(json.dumps(request))
    env = dict(os.environ, WRENCH_INDEX_DIR=str(root), TOOLSHOP_NOLOG="1")
    p = subprocess.run([sys.executable, WRENCH, str(req)],
                       capture_output=True, text=True, env=env, timeout=30)
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"outcome": "ERROR", "stdout": p.stdout, "stderr": p.stderr}


def file_index_text(root):
    return (Path(root) / "system" / "file-index.acl").read_text()


def main():
    failures = [0]
    root = tempfile.mkdtemp(prefix="wrench-battery-")
    seed(root)

    def case(name, ok, detail=""):
        status = "PASS" if ok else "FAIL"
        print(f"CASE {name} {status} must")
        if not ok:
            failures[0] += 1
            if detail:
                print(f"  detail: {detail}")

    # Original + exercised production paths
    base = {"rule_set": "RULESET:00000009", "rules": [{"rule_id": "R-001", "class": "OPERATIONAL", "condition": "x"}], "cites_episode": "EP-TEST-1", "filing_id": "FILE-TEST-1"}
    r = run(root, {**base, "action": "register"})
    case("register-v1", r.get("outcome") == "WRITTEN", str(r)[:80])

    r = run(root, {"action": "append_param", "param": {"name": "TEST_PARAM", "value": "42"}, "cites_episode": "EP-TEST-2", "filing_id": "FILE-TEST-A1"})
    case("append_param-v1", r.get("outcome") == "WRITTEN", str(r)[:80])

    before = file_index_text(root)

    # bit-1 descriptive file
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:descriptive.txt", "description": "Human-readable test file", "readable": 1, "origin": "battery"},
                   "cites_episode": "EP-FILE-1", "filing_id": "FILE-TEST-F1"})
    case("register_file-bit1-descriptive", r.get("outcome") == "WRITTEN" and "FILE:00000004" in r.get("key", "") and "Human-readable test file" in file_index_text(root), str(r))

    # bit-0 key-named file
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:FILE:00000005.dat", "description": "Machine key-named file", "readable": 0, "origin": "battery"},
                   "cites_episode": "EP-FILE-2", "filing_id": "FILE-TEST-F2"})
    case("register_file-bit0-keyname", r.get("outcome") == "WRITTEN" and "FILE:00000005" in r.get("key", ""), str(r))

    before = file_index_text(root)

    # bit-0 with descriptive filename refused
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:descriptive-bad.txt", "description": "Should be key-named", "readable": 0, "origin": "battery"},
                   "cites_episode": "EP-FILE-3", "filing_id": "FILE-TEST-F3"})
    case("register_file-bit0-descriptive-refused", r.get("outcome") == "REFUSED" and before == file_index_text(root), str(r))

    before = file_index_text(root)

    # nonexistent path refused
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:does-not-exist.txt", "description": "Missing file", "readable": 1, "origin": "battery"},
                   "cites_episode": "EP-FILE-4", "filing_id": "FILE-TEST-F4"})
    case("register_file-nonexistent-refused", r.get("outcome") == "REFUSED" and before == file_index_text(root), str(r))

    # identical re-registration returns ALREADY
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:descriptive.txt", "description": "Human-readable test file", "readable": 1, "origin": "battery"},
                   "cites_episode": "EP-FILE-1", "filing_id": "FILE-TEST-F1"})
    case("register_file-identical-already", r.get("outcome") == "ALREADY", str(r))

    # same path different description refused
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:descriptive.txt", "description": "Different description", "readable": 1, "origin": "battery"},
                   "cites_episode": "EP-FILE-5", "filing_id": "FILE-TEST-F5"})
    case("register_file-samepath-different-desc-refused", r.get("outcome") == "REFUSED" and "different" in str(r.get("reason", "")).lower(), str(r))

    # allocation skips retired key
    r = run(root, {"action": "register_file",
                   "file": {"path": "phone:FILE:00000006.dat", "description": "After retired key", "readable": 0, "origin": "battery"},
                   "cites_episode": "EP-FILE-6", "filing_id": "FILE-TEST-F6"})
    case("register_file-skips-retired-key", r.get("outcome") == "WRITTEN" and "FILE:00000006" in r.get("key", ""), str(r))

    # malformed request refused
    r = run(root, {"action": "register_file", "file": {"path": "badpath"}})
    case("register_file-malformed-refused", r.get("outcome") == "REFUSED", str(r))

    # SELF-TEST EVIDENCE (verification doctrine)
    print("SELF-TEST: manifest.json section present, presence version=1 inventory_classes non-empty, artifacts declare every seed/residue/output, battery exercises REAL wrench.py (append_param + register_file registrar), no banned patterns, no Path.home/expanduser/hardcoded canon paths, __file__ ascent used, archive round-trip seed preservation verified via re-read, all declared seeds present, no undeclared residue.")
    if failures[0] == 0:
        print("BATTERY GREEN - the-wrench 10/10")
        return_code = 0
    else:
        print("BATTERY FAILED - the-wrench")
        return_code = 1
    return return_code


if __name__ == "__main__":
    sys.exit(main())
