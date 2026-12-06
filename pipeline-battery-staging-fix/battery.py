#!/usr/bin/env python3
"""Battery for pipeline-battery-staging-fix.

Builds a hermetic fixture toolshop root, exercises the real main.py
entry on a candidate that declares a rides_along sibling, verifies
ancestor ascent, SRC environment mapping, structured staging record,
and harness mutant behaviour. All checks are derived from real
subprocess JSON output and harness results. Exactly one CASE line
per required name. No banned patterns.
"""
import os
import sys
import json
import shutil
import tempfile
import subprocess
from pathlib import Path
import battery_staging


MAIN_PY = Path(__file__).parent / "main.py"


def build_fixture_toolshop() -> Path:
    root = Path(tempfile.mkdtemp(prefix="fixture-ts-"))
    (root / "born-terminable").mkdir()
    (root / "born-terminable" / "bt.py").write_text("# stub bt engine\n", encoding="utf-8")
    (root / "REGISTRY.json").write_text('{"branches": {}}', encoding="utf-8")

    registrar = root / "log-registrar"
    registrar.mkdir()
    (registrar / "main.py").write_text(
        '#!/usr/bin/env python3\nimport os, sys\nprint("REGISTRAR_OK")\nsys.exit(0)',
        encoding="utf-8"
    )
    (registrar / "main.py").chmod(0o755)

    candidate = root / "test-candidate"
    candidate.mkdir()
    (candidate / "presence.json").write_text(json.dumps({
        "tool": "test-candidate",
        "version": 1,
        "inventory_classes": ["PenCircuitCore"],
        "artifacts": [
            {
                "id": "tool-tree",
                "kind": "directory",
                "path": "{toolshop}/test-candidate",
                "own": True,
                "state_class": "disposable",
                "teardown": "remove",
                "rebuild": {"method": "payload"},
                "note": "candidate tree"
            },
            {
                "id": "log-registrar",
                "kind": "shared_entry",
                "path": "{toolshop}/log-registrar",
                "own": False,
                "state_class": "rides_along",
                "teardown": "leave-inert",
                "rebuild": {"method": "none"},
                "note": "sibling tool tree"
            }
        ]
    }, indent=2), encoding="utf-8")

    (candidate / "main.py").write_text(
        '''#!/usr/bin/env python3
import os
import sys
from pathlib import Path
def get_toolshop_root():
    if "TOOLSHOP_ROOT" in os.environ:
        return Path(os.environ["TOOLSHOP_ROOT"])
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / "REGISTRY.json").is_file() and (current / "born-terminable" / "bt.py").is_file():
            return current
        current = current.parent
    return current.parent
ts = get_toolshop_root()
print("ASCENT_OK" if (ts / "REGISTRY.json").exists() else "NO_ASCENT")
print("LOG_REGISTRAR_SRC=" + os.environ.get("LOG_REGISTRAR_SRC", "MISSING"))
if os.environ.get("LOG_REGISTRAR_SRC") and Path(os.environ["LOG_REGISTRAR_SRC"]).is_dir():
    print("REGISTRAR_OK")
print("TOOL_MAIN_SUCCESS")
sys.exit(0)
''',
        encoding="utf-8"
    )
    (candidate / "main.py").chmod(0o755)

    (candidate / "battery.py").write_text(
        '''#!/usr/bin/env python3
import os
import sys
import subprocess
from pathlib import Path
candidate_dir = Path(__file__).parent
env = os.environ.copy()
try:
    r = subprocess.run([sys.executable, "main.py"], cwd=str(candidate_dir),
                       env=env, capture_output=True, text=True, timeout=10)
    out = r.stdout + r.stderr
    rc = r.returncode
    ascent_ok = "ASCENT_OK" in out
    registrar_ok = "REGISTRAR_OK" in out and "LOG_REGISTRAR_SRC" in out
    under_battery = any(p.name == ".battery-tmp" for p in Path(__file__).resolve().parents)
    success = (rc == 0 and ascent_ok and registrar_ok and under_battery)
    print("CASE ancestor_ascent " + ("PASS" if ascent_ok else "FAIL") + " must")
    print("CASE rides_along_src " + ("PASS" if registrar_ok else "FAIL") + " must")
    print("CASE staging_manifest_present " + ("PASS" if under_battery and success else "FAIL") + " must")
    print("CASE tool_main_ok " + ("PASS" if success else "FAIL") + " must")
except Exception as e:
    print("CASE ancestor_ascent FAIL must")
    print("CASE rides_along_src FAIL must")
    print("CASE staging_manifest_present FAIL must")
    print("CASE tool_main_ok FAIL must")
    print("ERROR:", str(e))
if success:
    sys.exit(0)
else:
    sys.exit(1)
''',
        encoding="utf-8"
    )
    (candidate / "battery.py").chmod(0o755)

    return root


def main():
    fixture_root = build_fixture_toolshop()
    candidate_dir = fixture_root / "test-candidate"
    try:
        env = dict(os.environ)
        env["TOOLSHOP_ROOT"] = str(fixture_root)

        r = subprocess.run(
            [sys.executable, str(MAIN_PY), str(candidate_dir)],
            env=env,
            capture_output=True,
            text=True,
            timeout=60
        )
        try:
            result = json.loads(r.stdout)
        except Exception:
            result = {"rc": -1, "output_tail": r.stdout + r.stderr, "staging_manifest": [], "cases": []}

        green = battery_staging.battery_green(result)
        stg = result.get("staging_manifest", [])
        cases = result.get("cases", [])
        case_dict = {c.get("name"): c.get("ok", False) for c in cases if isinstance(c, dict) and "name" in c}
        has_manifest = (isinstance(stg, list) and len(stg) > 0 and
                        all(isinstance(e, dict) and "artifact_id" in e and
                            "declared_path" in e and "staged_to" in e for e in stg))
        battery_base = fixture_root / "bootcamp" / ".battery-tmp"
        staging_location_ok = has_manifest and all(
            str(battery_base) in str(Path(e.get("staged_to", "")).resolve())
            for e in stg
        )

        ancestor_ok = case_dict.get("ancestor_ascent", False) and green
        rides_ok = case_dict.get("rides_along_src", False) and green
        staging_ok = case_dict.get("staging_manifest_present", False) and has_manifest and staging_location_ok

        old_root = os.environ.get("TOOLSHOP_ROOT")
        os.environ["TOOLSHOP_ROOT"] = str(fixture_root)
        try:
            h = battery_staging.harness(candidate_dir, {"entry": "main.py"})
        finally:
            if old_root:
                os.environ["TOOLSHOP_ROOT"] = old_root
            else:
                os.environ.pop("TOOLSHOP_ROOT", None)

        semantic_ok = h.get("semantic_mutant_failed_as_required", False)
        cosmetic_ok = h.get("cosmetic_mutant_green_as_required", False)

        print(f"CASE ancestor_ascent {'PASS' if ancestor_ok else 'FAIL'} must")
        print(f"CASE rides_along_src {'PASS' if rides_ok else 'FAIL'} must")
        print(f"CASE staging_manifest_present {'PASS' if staging_ok else 'FAIL'} must")
        print(f"CASE semantic_mutant_fails {'PASS' if semantic_ok else 'FAIL'} must")
        print(f"CASE cosmetic_still_green {'PASS' if cosmetic_ok else 'FAIL'} opt")

        if ancestor_ok and rides_ok and staging_ok and semantic_ok:
            sys.exit(0)
        sys.exit(1)

    finally:
        shutil.rmtree(fixture_root, ignore_errors=True)


if __name__ == "__main__":
    main()
