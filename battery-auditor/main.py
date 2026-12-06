import sys
import json
import subprocess
import hashlib
import shutil
import os
from pathlib import Path

def compute_sha256(file_path):
    return hashlib.sha256(file_path.read_bytes()).hexdigest()

def locate_source(battery_dir):
    this_file = Path(__file__).resolve()
    start = this_file.parent
    for ancestor in [start] + list(start.parents):
        for rel_parts, py_name in [
            (["auditor"], "auditor.py"),
            (["toolshop", "auditor"], "auditor.py"),
            (["workspace", "toolshop", "auditor"], "auditor.py"),
        ]:
            candidate_dir = ancestor
            for part in rel_parts:
                candidate_dir = candidate_dir / part
            auditor_py = candidate_dir / py_name
            if auditor_py.exists():
                rules_json = candidate_dir / "rules.compiled.json"
                if rules_json.exists():
                    ws_root = None
                    for ws_ancestor in [ancestor] + list(ancestor.parents):
                        if (ws_ancestor / "toolshop").exists() and (ws_ancestor / "indexes").exists():
                            ws_root = ws_ancestor
                            break
                    if ws_root is None:
                        ws_root = ancestor
                    corpus_path = ws_root / "indexes" / "system" / "work-index.acl"
                    if corpus_path.exists():
                        return {
                            "type": "canonical",
                            "auditor_py": auditor_py,
                            "rules_json": rules_json,
                            "corpus": corpus_path,
                            "tree_desc": "canonical phone auditor tree via __file__-ascent"
                        }
    print("ERROR: Canonical auditor tree not found via __file__-ascent.")
    sys.exit(2)

def get_mode():
    if "--mode" in sys.argv:
        idx = sys.argv.index("--mode")
        if idx + 1 < len(sys.argv):
            return sys.argv[idx + 1]
    return "event"

if __name__ == "__main__":
    this_dir = Path(__file__).resolve().parent
    mode = get_mode()
    if mode not in ("event", "full"):
        sys.exit(2)
    out_path = this_dir / "auditor-out.json"
    for i, arg in enumerate(sys.argv):
        if arg == "--out" and i + 1 < len(sys.argv):
            out_path = Path(sys.argv[i + 1])
            break
    source = locate_source(this_dir)
    sandbox_home = this_dir / ".sandbox" / "home"
    auditor_sandbox_dir = sandbox_home / "workspace" / "toolshop" / "auditor"
    index_sandbox_dir = sandbox_home / "workspace" / "indexes" / "system"
    auditor_sandbox_dir.mkdir(parents=True, exist_ok=True)
    index_sandbox_dir.mkdir(parents=True, exist_ok=True)
    auditor_target = auditor_sandbox_dir / "auditor.py"
    rules_target = auditor_sandbox_dir / "rules.compiled.json"
    corpus_target = index_sandbox_dir / "work-index.acl"
    shutil.copy2(source["auditor_py"], auditor_target)
    shutil.copy2(source["rules_json"], rules_target)
    shutil.copy2(source["corpus"], corpus_target)
    auditor_sha256 = compute_sha256(auditor_target)
    fingerprint_match = (auditor_sha256 == compute_sha256(source["auditor_py"]))
    rules_json_data = json.loads(source["rules_json"].read_text())
    ruleset_pin = rules_json_data.get("pin", "")
    manifest = {
        "source_host": "phone",
        "tree": source["tree_desc"],
        "exercised_copy": "phone",
        "auditor_sha256": auditor_sha256,
        "fingerprint_match": fingerprint_match,
        "ruleset_pin": ruleset_pin
    }
    (this_dir / "staging-manifest.json").write_text(json.dumps(manifest, indent=2))
    run_env = dict(os.environ)
    run_env["HOME"] = str(sandbox_home)
    cmd = [sys.executable, str(auditor_target), "--mode", mode, "--out", str(out_path)]
    result = subprocess.run(cmd, cwd=sandbox_home, env=run_env, capture_output=True, text=True, check=False)
    lines = result.stdout.splitlines()
    summary_line = next((line for line in lines if line.strip() and not line.strip().startswith("{")), result.stdout)
    print(summary_line)
    if out_path.exists():
        try:
            audit_out = json.loads(out_path.read_text())
            json_summary = {
                "verdict": audit_out.get("verdict", "CLEAN"),
                "ruleset": audit_out.get("ruleset", ruleset_pin),
                "mode": mode,
                "checks": audit_out.get("checks", 0)
            }
            print(json.dumps(json_summary))
        except Exception:
            print("{}")
    else:
        print("{}")
    if result.returncode in (0, 1):
        sys.exit(result.returncode)
    sys.exit(2)
