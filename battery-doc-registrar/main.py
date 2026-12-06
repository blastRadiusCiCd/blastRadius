#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

def main():
    tree_dir = Path(__file__).resolve().parent
    prod_path = tree_dir / "doc_registrar.py"
    if not prod_path.exists():
        print("missing carried production tool: doc_registrar.py")
        sys.exit(1)

    manifest_path = tree_dir / "staging-manifest.json"
    if not manifest_path.exists():
        print("missing staging-manifest.json")
        sys.exit(1)
    try:
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception:
        print("unreadable staging-manifest.json")
        sys.exit(1)

    if manifest.get("tool_record_pin") != "TOOL:00000002@2:14ea978ca0985529":
        print("tool_record_pin mismatch in staging manifest")
        sys.exit(1)
    if manifest.get("source_host") != "ymfm":
        print("source_host mismatch in staging manifest")
        sys.exit(1)

    computed = sha256(prod_path.read_bytes()).hexdigest()
    if computed != manifest.get("sha256"):
        print("staging integrity check failed: sha256 mismatch")
        sys.exit(1)

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        index_base = tmp / "indexes"
        (index_base / "system").mkdir(parents=True)
        tool_dir = tmp / "tool"
        tool_dir.mkdir(parents=True)
        staged_path = tmp / "doc_registrar.py"
        shutil.copy2(prod_path, staged_path)

        request = {
            "action": "register",
            "name": "battery-probe-document",
            "kind": "battery-probe",
            "resource": "battery-probe-resource",
            "filing_id": "battery-doc-registrar-probe",
            "cites": "staging-manifest"
        }
        req_path = tmp / "request.json"
        with open(req_path, "w", encoding="utf-8") as f:
            json.dump(request, f)

        env = os.environ.copy()
        env["DOC_INDEX_DIR"] = str(index_base)
        env["DOC_REGISTRAR_DIR"] = str(tool_dir)

        result = subprocess.run(
            [sys.executable, str(staged_path), str(req_path)],
            env=env,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print(f"production tool exited {result.returncode}")
            sys.exit(1)

        try:
            outcome = json.loads(result.stdout.strip())
        except Exception:
            print("failed to parse JSON outcome from production tool")
            sys.exit(1)

        if outcome.get("outcome") != "WRITTEN" or outcome.get("doc_id") != "DOC:00000001":
            print("outcome was not WRITTEN with DOC:00000001")
            sys.exit(1)

        index_file = index_base / "system" / "doc-index.acl"
        if not index_file.exists():
            print("index file was not created")
            sys.exit(1)

        lines = index_file.read_text(encoding="utf-8").strip().splitlines()
        if len(lines) != 1:
            print("expected exactly one record line")
            sys.exit(1)

        fields = [f.strip() for f in lines[0].split("|")]
        if (len(fields) != 7 or
            fields[0] != "DOC:00000001" or
            fields[1] != "battery-probe-document" or
            fields[2] != "battery-probe" or
            fields[3] != "battery-probe-resource" or
            fields[4] != "0" or
            fields[5] != "battery-doc-registrar-probe via doc-registrar" or
            not fields[6]):
            print("index record content mismatch")
            sys.exit(1)

        print(json.dumps(outcome, sort_keys=True))
        print("DOC-REGISTRAR EXERCISE OK doc_id=DOC:00000001")
    sys.exit(0)

if __name__ == "__main__":
    main()
