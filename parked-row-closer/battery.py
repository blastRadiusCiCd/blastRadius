#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


FIXTURE = r'''import json
from pathlib import Path
from datetime import datetime


def iso():
    return datetime.utcnow().isoformat() + "Z"


BACKLOG = Path(__file__).parent / "state" / "backlog.jsonl"


def load_jobs():
    """Last-wins per job_id over the append-only store; also returns
    the raw event list (for arrival/completion windowing)."""
    jobs, events = {}, []
    if BACKLOG.exists():
        for line in open(BACKLOG, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("job_id"):
                jobs[d["job_id"]] = d
                events.append(d)
    return jobs, events


def append_job(job, frm, to, evidence):
    job = dict(job)
    job["status"] = to
    job["updated_at"] = iso()
    job.setdefault("history", []).append(
        {"from": frm, "to": to, "ts": iso(), "evidence": evidence})
    BACKLOG.parent.mkdir(parents=True, exist_ok=True)
    with open(BACKLOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(job) + "\n")
    return job
'''


def print_case(name: str, result: str, kind: str = "must"):
    print(f"CASE {name} {result} {kind}")


def build_sandbox(promoted=True) -> Path:
    tmp = tempfile.mkdtemp()
    sandbox = Path(tmp)
    (sandbox / "parked-row-closer").mkdir()
    tb_dir = sandbox / "toolshop-backlog"
    (tb_dir / "state").mkdir(parents=True)
    this_dir = Path(__file__).parent
    shutil.copy2(this_dir / "main.py", sandbox / "parked-row-closer" / "main.py")
    (tb_dir / "toolshop_backlog.py").write_text(FIXTURE)
    registry = {
        "branches": {
            "main": [
                {
                    "id": "test-tool",
                    "status": "production" if promoted else "draft"
                }
            ]
        }
    }
    (sandbox / "REGISTRY.json").write_text(json.dumps(registry, indent=2))
    return sandbox


def run_tool(sandbox_root: Path) -> int:
    tool_dir = sandbox_root / "parked-row-closer"
    lib_dir = sandbox_root / "toolshop-backlog"
    env = {
        "PATH": os.environ.get("PATH", "/bin:/usr/bin"),
        "PYTHONPATH": str(lib_dir),
    }
    result = subprocess.run(
        [sys.executable, "main.py"],
        cwd=str(tool_dir),
        env=env,
        capture_output=True,
        text=True
    )
    return result.returncode


def get_current_jobs(sandbox_root: Path):
    lib_dir = sandbox_root / "toolshop-backlog"
    env = {
        "PATH": os.environ.get("PATH", "/bin:/usr/bin"),
        "PYTHONPATH": str(lib_dir),
    }
    code = """import json
import toolshop_backlog
jobs, _ = toolshop_backlog.load_jobs()
print(json.dumps(jobs))
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(sandbox_root),
        env=env,
        capture_output=True,
        text=True
    )
    if result.returncode == 0:
        try:
            return json.loads(result.stdout.strip())
        except Exception:
            return {}
    return {}


def setup_parked(sandbox_root: Path, job_id: str, tool_name: str):
    lib_dir = sandbox_root / "toolshop-backlog"
    env = {
        "PATH": os.environ.get("PATH", "/bin:/usr/bin"),
        "PYTHONPATH": str(lib_dir),
    }
    code = f"""import toolshop_backlog
record = {{
    "job_id": "{job_id}",
    "tool_name": "{tool_name}",
    "status": "parked",
    "priority": 10,
    "history": []
}}
toolshop_backlog.append_job(record, "new", "parked", "fixture parked row")
"""
    subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(sandbox_root),
        env=env,
        capture_output=True,
        text=True
    )


def case_real_closure():
    sandbox_root = build_sandbox(promoted=True)
    setup_parked(sandbox_root, "job-real-1", "test-tool")
    rc = run_tool(sandbox_root)
    if rc != 0:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-real-1")
    if not record or record.get("status") != "promoted":
        return False
    history = record.get("history", [])
    return any(
        isinstance(h, dict) and h.get("to") == "promoted" for h in history
    )


def case_no_op():
    sandbox_root = build_sandbox(promoted=False)
    setup_parked(sandbox_root, "job-noop-1", "test-tool")
    rc = run_tool(sandbox_root)
    if rc != 0:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-noop-1")
    return record and record.get("status") == "parked"


def case_idempotent_second_run():
    sandbox_root = build_sandbox(promoted=True)
    setup_parked(sandbox_root, "job-idem-1", "test-tool")
    run_tool(sandbox_root)
    rc2 = run_tool(sandbox_root)
    if rc2 != 0:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-idem-1")
    if not record or record.get("status") != "promoted":
        return False
    history = record.get("history", [])
    promoted_count = sum(
        1 for h in history
        if isinstance(h, dict) and h.get("to") == "promoted"
    )
    return promoted_count == 1


def case_tool_invokable():
    sandbox_root = build_sandbox(promoted=True)
    setup_parked(sandbox_root, "job-invoke-1", "test-tool")
    rc = run_tool(sandbox_root)
    return rc == 0


def main():
    print("parked-row-closer battery starting")
    must_names = ["real-closure", "no-op", "idempotent_second_run", "tool_invokable"]
    try:
        sandbox = build_sandbox(promoted=True)
        compile((sandbox / "toolshop-backlog" / "toolshop_backlog.py").read_text(encoding="utf-8"), "toolshop_backlog.py", "exec")
        must_cases = [
            ("real-closure", case_real_closure),
            ("no-op", case_no_op),
            ("idempotent_second_run", case_idempotent_second_run),
            ("tool_invokable", case_tool_invokable)
        ]
        all_must_pass = True
        for name, func in must_cases:
            try:
                if func():
                    print_case(name, "PASS")
                else:
                    print_case(name, "FAIL", "must")
                    all_must_pass = False
            except Exception as e:
                print_case(name, "FAIL", "must")
                print("Exception in", name, ":", str(e))
                all_must_pass = False
        if all_must_pass:
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception as e:
        print("BATTERY STAGING FAILURE:", str(e))
        for name in must_names:
            print_case(name, "FAIL", "must")
        sys.exit(1)


if __name__ == "__main__":
    main()
