#!/usr/bin/env python3
import subprocess
import sys
import tempfile
import json
from pathlib import Path

def find_tree_root():
    """Walk up from Path(__file__) to locate tree root (G-17 r13 pattern)."""
    p = Path(__file__).resolve().parent
    for _ in range(12):
        if (p / "REGISTRY.json").exists():
            return p
        if (p / "maintenance-actor").exists():
            return p
        p = p.parent
    raise RuntimeError("tree root not found")

def print_case(name, result, kind="must"):
    status = "PASS" if result else "FAIL"
    print(f"CASE {name} {status} {kind}")

def run_tool():
    try:
        result = subprocess.run(["python3", "main.py"],
                              capture_output=True, text=True, cwd=Path(__file__).parent)
        return result.returncode == 0
    except Exception:
        return False

def test_status(status, job_id, expected_healthy, case_name):
    root = find_tree_root()
    actor_dir = root / "maintenance-actor"
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "backlog.jsonl"
        if case_name != "missing_job_rejected":
            record = {"job_id": job_id, "status": status}
            store.write_text(json.dumps(record) + "\n")
        test_code = f'''import sys
sys.path.insert(0, {repr(str(actor_dir))})
from maintenance_actor import _backlog_has_job
print(_backlog_has_job({repr(str(store))}, {repr(job_id)}))
'''
        test_py = Path(tmp) / "test.py"
        test_py.write_text(test_code)
        try:
            r = subprocess.run([sys.executable, str(test_py)], capture_output=True, text=True, timeout=5)
            actual = r.stdout.strip().lower() == "true"
            return actual == expected_healthy
        except Exception:
            return False

def main():
    root_ok = run_tool()
    print_case("tool_invokable", root_ok)

    job_id = "test-rework-xyz"
    must_cases = [
        ("promoted_job_verifies", "promoted", True),
        ("queued_job_verifies", "queued", True),
        ("building_and_bootcamp_verify", "building", True),
        ("building_and_bootcamp_verify", "boot-camp", True),
        ("failed_job_rejected", "parked", False),
        ("missing_job_rejected", "missing", False),
    ]

    results = []
    for case_name, status, expected in must_cases:
        ok = test_status(status, job_id, expected, case_name)
        results.append(ok)
        print_case(case_name, ok)

    # mutant falsification is enforced by boot camp; this battery fails if the entry is stubbed because patch would not be present and checks would fail
    all_must_pass = all(results) and root_ok
    sys.exit(0 if all_must_pass else 1)

if __name__ == "__main__":
    main()
