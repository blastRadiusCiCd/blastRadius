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


def run_tool(sandbox_root: Path, args=None):
    if args is None:
        args = []
    tool_dir = sandbox_root / "parked-row-closer"
    lib_dir = sandbox_root / "toolshop-backlog"
    env = {
        "PATH": os.environ.get("PATH", "/bin:/usr/bin"),
        "PYTHONPATH": str(lib_dir),
    }
    cmd = [sys.executable, "main.py"] + args
    result = subprocess.run(
        cmd,
        cwd=str(tool_dir),
        env=env,
        capture_output=True,
        text=True
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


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


def setup_record(sandbox_root: Path, job_id: str, tool_name: str, initial_status: str, from_status: str = "new"):
    lib_dir = sandbox_root / "toolshop-backlog"
    env = {
        "PATH": os.environ.get("PATH", "/bin:/usr/bin"),
        "PYTHONPATH": str(lib_dir),
    }
    code = f"""import toolshop_backlog
record = {{
    "job_id": "{job_id}",
    "tool_name": "{tool_name}",
    "status": "{initial_status}",
    "priority": 10,
    "history": []
}}
toolshop_backlog.append_job(record, "{from_status}", "{initial_status}", "fixture setup")
"""
    subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(sandbox_root),
        env=env,
        capture_output=True,
        text=True
    )


def create_allowlist(sandbox_root: Path, job_ids, filename="allow.txt"):
    tool_dir = sandbox_root / "parked-row-closer"
    allow_path = tool_dir / filename
    content = "\n".join(job_ids)
    allow_path.write_text(content)
    return allow_path


def case_allowlist_closure():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-a", "test-tool", "parked")
    setup_record(sandbox_root, "job-a2", "test-tool", "promoted")
    create_allowlist(sandbox_root, ["job-a"])
    rc, stdout, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc != 0:
        return False
    if "CLOSED job-a test-tool successor=job-a2" not in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-a")
    if not record or record.get("status") != "promoted":
        return False
    history = record.get("history", [])
    promoted_count = sum(1 for h in history if isinstance(h, dict) and h.get("to") == "promoted")
    if promoted_count != 1:
        return False
    return True


def case_tierB_listed_skipped():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-b", "test-tool", "parked")
    create_allowlist(sandbox_root, ["job-b"])
    rc, stdout, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc != 0:
        return False
    if "SKIP job-b no-promoted-successor-same-tool" not in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-b")
    return record is not None and record.get("status") == "parked"


def case_unlisted_untouched():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-c", "test-tool", "parked")
    setup_record(sandbox_root, "job-c2", "test-tool", "promoted")
    create_allowlist(sandbox_root, ["job-x"])
    rc, stdout, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc != 0:
        return False
    if "SKIP job-x unknown-job-id" not in stdout:
        return False
    if "CLOSED" in stdout or "job-c" in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-c")
    return record is not None and record.get("status") == "parked"


def case_no_allowlist_closes_nothing():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-d", "test-tool", "parked")
    setup_record(sandbox_root, "job-d2", "test-tool", "promoted")
    rc, stdout, _ = run_tool(sandbox_root, [])
    if rc != 0:
        return False
    if "NO ALLOW-LIST: closing nothing" not in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-d")
    return record is not None and record.get("status") == "parked"


def case_empty_allowlist_closes_nothing():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-e", "test-tool", "parked")
    setup_record(sandbox_root, "job-e2", "test-tool", "promoted")
    create_allowlist(sandbox_root, [], "empty.txt")
    rc, stdout, _ = run_tool(sandbox_root, ["empty.txt"])
    if rc != 0:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-e")
    return record is not None and record.get("status") == "parked"


def case_idempotent_second_run():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-f", "test-tool", "parked")
    setup_record(sandbox_root, "job-f2", "test-tool", "promoted")
    create_allowlist(sandbox_root, ["job-f"])
    rc1, stdout1, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc1 != 0 or "CLOSED job-f test-tool successor=job-f2" not in stdout1:
        return False
    rc2, stdout2, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc2 != 0 or "CLOSED" in stdout2:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-f")
    if not record or record.get("status") != "promoted":
        return False
    history = record.get("history", [])
    promoted_count = sum(1 for h in history if isinstance(h, dict) and h.get("to") == "promoted")
    return promoted_count == 1


def case_no_op():
    sandbox_root = build_sandbox(promoted=False)
    setup_record(sandbox_root, "job-g", "test-tool", "parked")
    setup_record(sandbox_root, "job-g2", "test-tool", "promoted")
    create_allowlist(sandbox_root, ["job-g"])
    rc, stdout, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc != 0:
        return False
    if "SKIP job-g tool-not-production" not in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-g")
    return record is not None and record.get("status") == "parked"


def case_earlier_generation_not_successor():
    sandbox_root = build_sandbox(promoted=True)
    setup_record(sandbox_root, "job-xr3", "test-tool", "parked")
    setup_record(sandbox_root, "job-xr1", "test-tool", "promoted")
    create_allowlist(sandbox_root, ["job-xr3"])
    rc, stdout, _ = run_tool(sandbox_root, ["allow.txt"])
    if rc != 0:
        return False
    if "SKIP job-xr3 no-promoted-successor-same-tool" not in stdout:
        return False
    if "CLOSED" in stdout:
        return False
    jobs = get_current_jobs(sandbox_root)
    record = jobs.get("job-xr3")
    return record is not None and record.get("status") == "parked"


def case_tool_invokable():
    sandbox_root = build_sandbox(promoted=True)
    rc, stdout, _ = run_tool(sandbox_root, ["--self-test"])
    if rc != 0:
        return False
    return "ROOT=" in stdout


def main():
    print("parked-row-closer battery starting")
    must_names = ["allowlist-closure", "tierB-listed-skipped", "unlisted-untouched", "no-allowlist-closes-nothing", "empty-allowlist-closes-nothing", "idempotent_second_run", "no-op", "tool_invokable", "earlier-generation-not-successor"]
    try:
        sandbox = build_sandbox(promoted=True)
        compile((sandbox / "toolshop-backlog" / "toolshop_backlog.py").read_text(encoding="utf-8"), "toolshop_backlog.py", "exec")
        must_cases = [
            ("allowlist-closure", case_allowlist_closure),
            ("tierB-listed-skipped", case_tierB_listed_skipped),
            ("unlisted-untouched", case_unlisted_untouched),
            ("no-allowlist-closes-nothing", case_no_allowlist_closes_nothing),
            ("empty-allowlist-closes-nothing", case_empty_allowlist_closes_nothing),
            ("idempotent_second_run", case_idempotent_second_run),
            ("no-op", case_no_op),
            ("tool_invokable", case_tool_invokable),
            ("earlier-generation-not-successor", case_earlier_generation_not_successor)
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
