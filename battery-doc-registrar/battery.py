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

def case_entry_invokable():
    tree_dir = Path(__file__).resolve().parent
    result = subprocess.run(
        [sys.executable, str(tree_dir / "main.py")],
        cwd=str(tree_dir),
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise AssertionError(f"main.py returned {result.returncode}")
    if "DOC:00000001" not in result.stdout:
        raise AssertionError("stdout missing DOC:00000001")

def stage_production(base_dir):
    tree_dir = Path(__file__).resolve().parent
    src = tree_dir / "doc_registrar.py"
    dst = Path(base_dir) / "doc_registrar.py"
    shutil.copy2(src, dst)
    return dst

def write_request(base_dir, request):
    path = Path(base_dir) / "request.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(request, f)
    return path

def case_real_registrar_behaviour():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        req = {
            "action": "register",
            "name": "battery-probe-document",
            "kind": "battery-probe",
            "resource": "battery-probe-resource",
            "filing_id": "battery-doc-registrar-probe",
            "cites": "staging-manifest"
        }
        req_path = write_request(tmp, req)
        env = os.environ.copy()
        env["DOC_INDEX_DIR"] = str(index_dir)
        env["DOC_REGISTRAR_DIR"] = str(tool_dir)
        r = subprocess.run(
            [sys.executable, str(staged), str(req_path)],
            env=env, capture_output=True, text=True
        )
        if r.returncode != 0:
            raise AssertionError("expected exit 0")
        outcome = json.loads(r.stdout.strip())
        if outcome.get("outcome") != "WRITTEN" or outcome.get("doc_id") != "DOC:00000001":
            raise AssertionError("unexpected outcome")
        idx = index_dir / "system" / "doc-index.acl"
        if not idx.exists():
            raise AssertionError("index missing")
        lines = idx.read_text(encoding="utf-8").strip().splitlines()
        if len(lines) != 1:
            raise AssertionError("expected one record")
        fields = [x.strip() for x in lines[0].split("|")]
        if len(fields) != 7 or fields[4] != "0" or fields[5] != "battery-doc-registrar-probe via doc-registrar":
            raise AssertionError("record content mismatch")

def case_duplicate_resource_refused():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        env = os.environ.copy()
        env["DOC_INDEX_DIR"] = str(index_dir)
        env["DOC_REGISTRAR_DIR"] = str(tool_dir)

        req1 = {"action":"register","name":"probe1","kind":"test","resource":"dup-resource","filing_id":"p1","cites":"test"}
        rp1 = write_request(tmp, req1)
        r1 = subprocess.run([sys.executable, str(staged), str(rp1)], env=env, capture_output=True, text=True)
        if r1.returncode != 0:
            raise AssertionError("first register failed")

        req2 = {"action":"register","name":"probe2","kind":"test","resource":"dup-resource","filing_id":"p2","cites":"test"}
        rp2 = write_request(tmp, req2)
        r2 = subprocess.run([sys.executable, str(staged), str(rp2)], env=env, capture_output=True, text=True)
        if r2.returncode != 1:
            raise AssertionError("duplicate did not exit 1")
        outcome = json.loads(r2.stdout.strip())
        if outcome.get("outcome") != "REFUSED":
            raise AssertionError("expected REFUSED")

        idx = index_dir / "system" / "doc-index.acl"
        lines = idx.read_text(encoding="utf-8").strip().splitlines()
        if len(lines) != 1:
            raise AssertionError("index must contain exactly one record")

def case_unauthorized_write_refused():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        env = os.environ.copy()
        env["DOC_INDEX_DIR"] = str(index_dir)
        env["DOC_REGISTRAR_DIR"] = str(tool_dir)

        req = {"action":"register","name":"bad","kind":"bad","resource":"badres"}
        rp = write_request(tmp, req)
        r = subprocess.run([sys.executable, str(staged), str(rp)], env=env, capture_output=True, text=True)
        if r.returncode != 1:
            raise AssertionError("expected exit 1")
        outcome = json.loads(r.stdout.strip())
        if outcome.get("outcome") != "REFUSED":
            raise AssertionError("expected REFUSED")

        idx = index_dir / "system" / "doc-index.acl"
        if idx.exists() and idx.read_text(encoding="utf-8").strip():
            raise AssertionError("index must not be written on refusal")

def case_retire_and_reregister():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        staged = stage_production(tmp)
        index_dir = tmp / "indexes"
        (index_dir / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        env = os.environ.copy()
        env["DOC_INDEX_DIR"] = str(index_dir)
        env["DOC_REGISTRAR_DIR"] = str(tool_dir)

        r1 = {"action":"register","name":"R","kind":"test","resource":"R-res","filing_id":"f1","cites":"c1"}
        rp = write_request(tmp, r1)
        res1 = subprocess.run([sys.executable, str(staged), str(rp)], env=env, capture_output=True, text=True)
        if res1.returncode != 0:
            raise AssertionError("initial register failed")
        oid = json.loads(res1.stdout.strip())["doc_id"]

        retire = {"action":"retire","doc_id":oid,"filing_id":"f2","cites":"c2"}
        rp = write_request(tmp, retire)
        resr = subprocess.run([sys.executable, str(staged), str(rp)], env=env, capture_output=True, text=True)
        if resr.returncode != 0:
            raise AssertionError("retire failed")

        r2 = {"action":"register","name":"R","kind":"test","resource":"R-res","filing_id":"f3","cites":"c3"}
        rp = write_request(tmp, r2)
        res2 = subprocess.run([sys.executable, str(staged), str(rp)], env=env, capture_output=True, text=True)
        if res2.returncode != 0:
            raise AssertionError("second register failed")
        outcome2 = json.loads(res2.stdout.strip())
        if outcome2.get("doc_id") != "DOC:00000002":
            raise AssertionError("expected DOC:00000002 on re-register")

        content = (index_dir / "system" / "doc-index.acl").read_text(encoding="utf-8")
        records = {}
        for line in content.splitlines():
            if line.strip() and not line.startswith("#"):
                parts = [p.strip() for p in line.split("|")]
                if len(parts) == 7 and parts[0].startswith("DOC:"):
                    records[parts[0]] = parts
        if records.get("DOC:00000001", [""]*5)[4] != "1":
            raise AssertionError("DOC:00000001 must show bit 1")
        if records.get("DOC:00000002", [""]*5)[4] != "0":
            raise AssertionError("DOC:00000002 must show bit 0")

def case_staging_integrity():
    tree_dir = Path(__file__).resolve().parent
    with open(tree_dir / "staging-manifest.json", encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("tool_record_pin") != "TOOL:00000002@2:14ea978ca0985529":
        raise AssertionError("tool_record_pin mismatch")
    if manifest.get("source_host") != "ymfm":
        raise AssertionError("source_host mismatch")
    prod = tree_dir / "doc_registrar.py"
    if sha256(prod.read_bytes()).hexdigest() != manifest.get("sha256"):
        raise AssertionError("sha256 mismatch")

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
            cwd=str(tree_dir), env=env, capture_output=True, text=True
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed under isolated HOME")
    after = snapshot()
    if before != after:
        raise AssertionError("tree was modified")
    homepath = Path(td)
    if list(homepath.rglob("doc-index.acl")):
        raise AssertionError("doc-index.acl found under HOME")

def case_no_outside_writes():
    with tempfile.TemporaryDirectory() as td:
        home = Path(td)
        (home / "workspace").mkdir()
        before = {str(p.relative_to(home)) for p in home.rglob("*") if p.is_file()}
        env = os.environ.copy()
        env["HOME"] = str(home)
        tree_dir = Path(__file__).resolve().parent
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir), env=env, capture_output=True, text=True
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed")
        after = {str(p.relative_to(home)) for p in home.rglob("*") if p.is_file()}
        if before != after:
            raise AssertionError("files written outside sandbox")

def case_hygiene_compliant():
    with tempfile.TemporaryDirectory() as td:
        home = Path(td)
        (home / "INPUT").mkdir()
        env = os.environ.copy()
        env["HOME"] = str(home)
        tree_dir = Path(__file__).resolve().parent
        r = subprocess.run(
            [sys.executable, str(tree_dir / "main.py")],
            cwd=str(tree_dir), env=env, capture_output=True, text=True
        )
        if r.returncode != 0:
            raise AssertionError("main.py failed in hygiene test")
        if any((home / "INPUT").iterdir()):
            raise AssertionError("INPUT/ was not left empty")
        forbidden = {"doc-index.acl", "doc-registrar.log"}
        for p in list(home.rglob("*")) + list(tree_dir.rglob("*")):
            if p.name in forbidden:
                raise AssertionError(f"forbidden persistent file {p.name} found outside sandbox")

def run_all():
    cases = [
        ("entry_invokable", case_entry_invokable),
        ("real_registrar_behaviour", case_real_registrar_behaviour),
        ("duplicate_resource_refused", case_duplicate_resource_refused),
        ("unauthorized_write_refused", case_unauthorized_write_refused),
        ("retire_and_reregister", case_retire_and_reregister),
        ("staging_integrity", case_staging_integrity),
        ("sandbox_isolation", case_sandbox_isolation),
        ("no_outside_writes", case_no_outside_writes),
        ("hygiene_compliant", case_hygiene_compliant),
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
