#!/usr/bin/env python3
"""Battery for coverage-checker-stuck-work-amendment.

Follows promotion-pipeline battery protocol exactly: one CASE line per case,
must/opt suffix, exit 0 only when every must case passes.
Falsifiable against mutants: fails when entry is stubbed, stays green on comment-only change.
Uses real invocations against fixtures.
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY = HERE / "coverage_checker_stuck_work_amendment.py"

def run(cmd, cwd=None, extra_env=None):
    env = dict(os.environ)
    env.update(extra_env or {})
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    return subprocess.run(cmd, cwd=cwd or HERE, capture_output=True, text=True, env=env, timeout=60)

def case(name, outcome, kind="must"):
    """Print the CASE line and return a (name, outcome, kind) tuple for bookkeeping."""
    print(f"CASE {name} {outcome} {kind}")
    return (name, outcome, kind)

def fixture_env(td):
    td = Path(td)
    return {
        "TB_BACKLOG": str(td / "backlog.jsonl"),
        "TB_FEEDER_QUEUE": str(td / "feeder-queue"),
        "TB_FEEDER_INDEX": str(td / "empty-index.jsonl"),
    }

def main():
    cases = []

    # must: hardening refusal (close condition a)
    res = run([sys.executable, str(ENTRY), "--test-hardening"], cwd=HERE)
    passed = "HARDENING-TEST PASS" in (res.stdout + res.stderr)
    cases.append(case("intake-hardening-refusal", "PASS" if passed else "FAIL", "must"))

    # must: class-7 finding on seeded stuck item (close condition b)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        fixture_backlog = td / "backlog.jsonl"
        old_ts = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
        fixture_backlog.write_text(json.dumps({
            "job_id": "tsb-stuck-test",
            "status": "queued",
            "history": [{"to": "queued", "ts": old_ts, "evidence": ""}]
        }) + "\n")

        # fixture break-filer: mimics the real filer's contract (JSON on
        # stdin via --input -, prints a FILED verdict, exit 0) and records
        # the manifest it received so the case can verify the filing.
        filer_dir = td / "filer"
        filer_dir.mkdir()
        fake_filer = filer_dir / "break_filer.py"
        fake_filer.write_text(
            "#!/usr/bin/env python3\n"
            "import sys, json, pathlib\n"
            "data = json.load(sys.stdin)\n"
            "out = pathlib.Path(sys.argv[0]).parent / 'filed_manifest.json'\n"
            "out.write_text(json.dumps(data, indent=2))\n"
            "print('FILED fixture-1 -> fixture-inbox')\n"
            "sys.exit(0)\n"
        )
        fake_filer.chmod(0o755)

        env = fixture_env(td)
        env["TB_BREAK_FILER"] = str(fake_filer)
        (td / "feeder-queue" / "inbox").mkdir(parents=True)
        res = run([sys.executable, str(ENTRY), "--live"], extra_env=env)
        output = res.stdout + res.stderr
        recorded = filer_dir / "filed_manifest.json"
        passed = ("class-7" in output.lower() and "FILED" in output
                  and recorded.exists()
                  and "tsb-stuck-test" in recorded.read_text())
        cases.append(case("class-7-stuck-finding", "PASS" if passed else "FAIL", "must"))

    # opt: clean system produces zero findings (real invocation on an empty fixture)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "backlog.jsonl").write_text("")
        (td / "feeder-queue" / "inbox").mkdir(parents=True)
        res = run([sys.executable, str(ENTRY), "--live"], extra_env=fixture_env(td))
        output = res.stdout + res.stderr
        passed = res.returncode == 0 and "CLASS-7-SCAN 0 findings" in output
        cases.append(case("clean-system-zero-findings", "PASS" if passed else "FAIL", "opt"))

    # must: entry-not-stubbed — real invocation of the manifest entry; a
    # stubbed entry (exit 3, or no real output marker) fails this case.
    manifest = json.loads((HERE / "manifest.json").read_text())
    entry_file = HERE / manifest["entry"]
    stub_res = run([sys.executable, str(entry_file), "--test-hardening"], cwd=HERE)
    stub_out = stub_res.stdout + stub_res.stderr
    passed = stub_res.returncode != 3 and "HARDENING-TEST PASS" in stub_out
    cases.append(case("entry-not-stubbed", "PASS" if passed else "FAIL", "must"))

    ok = all(outcome == "PASS" for _name, outcome, kind in cases if kind == "must")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
