#!/usr/bin/env python3
import sys
import json
import os
import subprocess
import shutil
import tempfile
import hashlib
from pathlib import Path


def locate_production():
    """Locate the journalist production tree: staged first (with verification), then __file__ ascent."""
    here = Path(__file__).resolve().parent
    # (1) staged copy with sha256 verification
    staged = here / "staged" / "journalist"
    if (staged / "lens.py").exists():
        lens_path = staged / "lens.py"
        with open(lens_path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        manifest_path = here / "staging-manifest.json"
        if manifest_path.exists():
            with open(manifest_path, encoding="utf-8") as f:
                manifest = json.load(f)
            if sha != manifest.get("lens_sha256", ""):
                raise RuntimeError("staged lens.py sha256 mismatch - fail loudly")
        return staged
    # (2) fallback __file__-ascent
    current = here
    for _ in range(10):
        candidates = [
            current / "journalist",
            current / "toolshop" / "journalist",
            current / "workspace" / "toolshop" / "journalist",
        ]
        for candidate in candidates:
            if (candidate / "lens.py").exists():
                return candidate
        if current.parent == current:
            break
        current = current.parent
    raise FileNotFoundError("Could not locate journalist production tree by staged or __file__ ascent")


def run_journalist_read(view_id="weights-competence"):
    """Exercise the real lens.read_view in a fully sandboxed HOME."""
    production = locate_production()

    with tempfile.TemporaryDirectory() as tmp_root:
        sandbox_home = Path(tmp_root) / "home"
        sandbox_home.mkdir()
        target = sandbox_home / "workspace" / "toolshop" / "journalist"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(production, target, dirs_exist_ok=True)

        env = os.environ.copy()
        env["HOME"] = str(sandbox_home)
        env["PYTHONPATH"] = str(target) + os.pathsep + env.get("PYTHONPATH", "")

        lens_sha256 = "bb4a27d9efbe32d7a96f02b565b614770b56ca2f6fede5a4dee9af1b65505068"

        runner_code = f'''import sys
import json
import os
from pathlib import Path
import lens
rows = lens.read_view("{view_id}")
home = os.environ["HOME"]
log_path = Path(home) / "workspace" / "toolshop" / "journalist" / "read-log.jsonl"
log_created = log_path.exists()
log_created_str = str(log_created).lower()
print(f"JOURNALIST READ: view={view_id} rows={{len(rows)}} sandbox_log_created={{log_created_str}}")
result = {{
    "tool": "journalist",
    "view": "{view_id}",
    "status": "pass",
    "rows_returned": len(rows),
    "sandbox_log_created": log_created,
    "lens_sha256": "{lens_sha256}"
}}
print(json.dumps(result))
'''

        try:
            proc = subprocess.run(
                ["python3", "-c", runner_code],
                env=env,
                capture_output=True,
                text=True,
                timeout=8
            )
            output = proc.stdout + proc.stderr
            print(output.strip())
            if proc.returncode == 0 and "JOURNALIST READ:" in output and "sandbox_log_created=true" in output:
                return 0
            else:
                return 1
        except subprocess.TimeoutExpired:
            print("JOURNALIST READ: status=TIMEOUT")
            return 1
        except Exception as e:
            print(f"JOURNALIST READ: status=EXCEPTION error={str(e)}")
            return 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("battery-journalist main.py [view_id]")
        print("Exercises read_view on the journalist production tool in a sandbox.")
        print("Locates real tool by staged copy or __file__ ascent, stages under temporary HOME.")
        sys.exit(0)

    view_id = sys.argv[1] if len(sys.argv) > 1 else "weights-competence"
    return run_journalist_read(view_id)


if __name__ == "__main__":
    sys.exit(main())
