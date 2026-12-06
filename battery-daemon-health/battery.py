import sys
import subprocess
import ast
import json
from pathlib import Path

def run():
    battery_dir = Path(__file__).resolve().parent
    main_path = battery_dir / "main.py"

    if main_path.is_file():
        print("CASE entry_present PASS must")
    else:
        print("CASE entry_present FAIL must")
        sys.exit(1)

    staged = battery_dir / "staged-daemon-health"
    if ((staged / "daemon_health.py").exists() and
        (staged / "tool-record.json").exists() and
        (staged / "fixture-20261203/fixture.json").exists()):
        print("CASE staged_tool_present PASS must")
    else:
        print("CASE staged_tool_present FAIL must")
        sys.exit(1)

    before = {str(p.relative_to(battery_dir)) for p in battery_dir.rglob("**/*") if p.is_file()}

    result = subprocess.run(
        [sys.executable, str(main_path)],
        capture_output=True,
        text=True,
        cwd=battery_dir
    )
    output = result.stdout + "\n" + result.stderr
    rc = result.returncode

    after = {str(p.relative_to(battery_dir)) for p in battery_dir.rglob("**/*") if p.is_file()}
    created = after - before
    allowed = {"staged-daemon-health/STAGING-MANIFEST.json"}
    isolation_created_ok = created.issubset(allowed)

    main_source = main_path.read_text()

    manifest_path = staged / "STAGING-MANIFEST.json"
    if manifest_path.is_file():
        try:
            with open(manifest_path) as f:
                data = json.load(f)
            if isinstance(data, dict) and "tool_record_pin" in data and "computed_sha256" in data:
                print("CASE staging_manifest_verified PASS must")
            else:
                print("CASE staging_manifest_verified FAIL must")
                sys.exit(1)
        except Exception:
            print("CASE staging_manifest_verified FAIL must")
            sys.exit(1)
    else:
        if "STAGING MANIFEST:" in output and "tool_record_pin=" in output:
            print("CASE staging_manifest_verified PASS must")
        else:
            print("CASE staging_manifest_verified FAIL must")
            sys.exit(1)

    if (rc == 0 and "BROKEN dispatcher" in output and
        "daemon_health output:" in output):
        print("CASE real_behaviour_clean PASS must")
    else:
        print("CASE real_behaviour_clean FAIL must")
        sys.exit(1)

    forbidden = ["not staged", "sandbox mechanics verified"]
    if any(f in output for f in forbidden) or any(f in main_source for f in forbidden):
        print("CASE no_missing_tool_branch FAIL must")
        sys.exit(1)
    print("CASE no_missing_tool_branch PASS must")

    if ("TemporaryDirectory" in main_source and "copytree" in main_source and
        rc == 0 and isolation_created_ok):
        print("CASE sandbox_isolation PASS must")
    else:
        print("CASE sandbox_isolation FAIL must")
        sys.exit(1)

    try:
        tree = ast.parse(main_source)
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
        if all(m in sys.stdlib_module_names for m in imports):
            print("CASE hygiene_compliant PASS must")
        else:
            print("CASE hygiene_compliant FAIL must")
            sys.exit(1)
    except Exception:
        print("CASE hygiene_compliant FAIL must")
        sys.exit(1)

    sys.exit(0)

if __name__ == "__main__":
    run()
