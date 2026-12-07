#!/usr/bin/env python3
import json
import os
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

def write_request(base_dir, request):
    path = Path(base_dir) / "request.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(request, f)
    return path

def stage_production(base_dir):
    tree_dir = Path(__file__).resolve().parent
    src = tree_dir / "staged" / "log_registrar.py"
    dst = Path(base_dir) / "log_registrar.py"
    shutil.copy2(src, dst)
    return dst

def case_staged_integrity():
    tree_dir = Path(__file__).resolve().parent
    with open(tree_dir / "staging-manifest.json", encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("source_host") != "ymfm":
        raise AssertionError("source_host mismatch")
    staged_dir = tree_dir / "staged"
    for fname, expected_hash in manifest["log_registrar"].items():
        fpath = staged_dir / fname
        if not fpath.exists():
            raise AssertionError(f"missing staged/{fname}")
        actual = sha256(fpath.read_bytes()).hexdigest()
        if actual != expected_hash:
            raise AssertionError(f"sha256 mismatch for {fname}")
    if not (staged_dir / "shape_migrate.py").exists():
        raise AssertionError("shape_migrate.py missing from staged")

def case_register_log():
    tree_dir = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        req = {
            "action": "shape_register",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "disc": "battery-test",
            "filing_id": "battery-log-registrar-probe",
            "cites": "staging-manifest"
        }
        rp = write_request(tmp, req)
        env = os.environ.copy()
        env["LOG_INDEX_DIR"] = str(index_dir)
        env["LOG_REGISTRAR_DIR"] = str(tool_dir)
        r = subprocess.run(
            [sys.executable, str(staged), str(rp)],
            env=env, capture_output=True, text=True, timeout=20
        )
        if r.returncode != 0:
            raise AssertionError("shape_register failed")
        shape_out = json.loads(r.stdout.strip().splitlines()[-1])
        shape_id = shape_out.get("shape_id")

        req = {
            "action": "register",
            "name": "battery-probe-log",
            "view": "probe",
            "writer": "CMP:00000001",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "path": "/tmp/battery-probe.log",
            "disc": "probe",
            "shape_id": shape_id,
            "filing_id": "battery-log-registrar-probe",
            "cites": "staging-manifest"
        }
        rp = write_request(tmp, req)
        r = subprocess.run(
            [sys.executable, str(staged), str(rp)],
            env=env, capture_output=True, text=True, timeout=20
        )
        if r.returncode != 0:
            raise AssertionError("register failed")
        outcome = json.loads(r.stdout.strip().splitlines()[-1])
        if outcome.get("outcome") != "WRITTEN" or outcome.get("log_id") != "LOG:00000001":
            raise AssertionError("unexpected outcome")
        idx = index_dir / "system" / "log-index.acl"
        if not idx.exists():
            raise AssertionError("log-index.acl missing")
        lines = [line.strip() for line in idx.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
        if len(lines) != 1:
            raise AssertionError("exactly one log record expected")

def case_duplicate_refused():
    tree_dir = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        env = os.environ.copy()
        env["LOG_INDEX_DIR"] = str(index_dir)
        env["LOG_REGISTRAR_DIR"] = str(tool_dir)

        # shape
        shape_req = {
            "action": "shape_register",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "disc": "battery-test",
            "filing_id": "p1",
            "cites": "test"
        }
        rp = write_request(tmp, shape_req)
        r = subprocess.run([sys.executable, str(staged), str(rp)], env=env, capture_output=True, text=True, timeout=20)
        shape_out = json.loads(r.stdout.strip().splitlines()[-1])
        shape_id = shape_out["shape_id"]

        # first register
        req1 = {
            "action": "register",
            "name": "probe1",
            "view": "test",
            "writer": "CMP:00000001",
            "columns": "ts:timestamp,component:typed-id,view:text-reference,string:inline-text",
            "floor": "timestamp+component+view+string",
            "path": "duplicate-path.log",
            "disc": "test",
            "shape_id": shape_id,
            "filing_id": "p1",
            "cites": "test"
        }
        rp1 = write_request(tmp, req1)
        r1 = subprocess.run([sys.executable, str(staged), str(rp1)], env=env, capture_output=True, text=True, timeout=20)
        if r1.returncode != 0:
            raise AssertionError("first register failed")

        # duplicate path must be refused
        req2 = dict(req1)
        req2["name"] = "probe2"
        req2["filing_id"] = "p2"
        req2["cites"] = "test2"
        rp2 = write_request(tmp, req2)
        r2 = subprocess.run([sys.executable, str(staged), str(rp2)], env=env, capture_output=True, text=True, timeout=20)
        if r2.returncode != 1:
            raise AssertionError("duplicate did not exit 1")
        outcome = json.loads(r2.stdout.strip().splitlines()[-1])
        if outcome.get("outcome") != "REFUSED":
            raise AssertionError("expected REFUSED outcome")

        # exactly one shape record + one log record
        log_idx = index_dir / "system" / "log-index.acl"
        shape_idx = index_dir / "system" / "shape-index.acl"
        log_lines = [line for line in log_idx.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
        shape_lines = [line for line in shape_idx.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
        if len(log_lines) != 1 or len(shape_lines) != 1:
            raise AssertionError("exactly one shape + one log record expected after duplicate refusal")

def case_sandbox_isolation():
    tree_dir = Path(__file__).resolve().parent
    def snapshot():
        return {str(p.relative_to(tree_dir)) for p in tree_dir.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    before = snapshot()
    with tempfile.TemporaryDirectory() as td:
        env = os.environ.copy()
        env["HOME"] = td
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir), env=env, capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            raise AssertionError(f"main.py returned {r.returncode}")
    after = snapshot()
    if before != after:
        raise AssertionError("tree was modified")
    homepath = Path(td)
    if list(homepath.rglob("*.acl")) or list(homepath.rglob("*.log")):
        raise AssertionError("index or log file found under isolated HOME")

def case_hygiene_no_inbox_fixtures():
    with tempfile.TemporaryDirectory() as td:
        home = Path(td)
        (home / "INPUT").mkdir()
        env = os.environ.copy()
        env["HOME"] = str(home)
        tree_dir = Path(__file__).resolve().parent
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir), env=env, capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed in hygiene test")
        if any((home / "INPUT").iterdir()):
            raise AssertionError("INPUT/ was not left empty")
        forbidden = {"log-index.acl", "shape-index.acl", "log-registrar.log"}
        for p in list(home.rglob("*")) + list(tree_dir.rglob("*")):
            if p.name in forbidden and "staged" not in str(p):
                raise AssertionError(f"forbidden persistent file {p.name} found outside sandbox")

def run_all():
    cases = [
        ("staged_integrity", case_staged_integrity),
        ("register_log", case_register_log),
        ("duplicate_refused", case_duplicate_refused),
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
