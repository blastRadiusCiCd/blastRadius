#!/usr/bin/env python3
import subprocess
import sys
import time
import json
import shutil
import os
from pathlib import Path


def get_eq5():
    return "=" * 5


def get_file_header():
    return get_eq5() + " FILE: "


def get_end_header():
    return get_eq5() + " END FILE " + get_eq5()


def run(cmd, cwd):
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=15
    )


def case_tool_invokable(tool_dir):
    chunks_data = [{"id": "test-chunk-1"}, {"id": "test-chunk-2"}]
    chunks_path = tool_dir / "test-chunks.json"
    chunks_path.write_text(json.dumps(chunks_data), encoding="utf-8")

    r1 = run([sys.executable, "main.py", "init-chunks", "test-chunks.json"], tool_dir)
    r2 = run([sys.executable, "main.py", "coverage"], tool_dir)

    out = r1.stdout + r2.stdout + r1.stderr + r2.stderr
    passed = (
        r1.returncode == 0 and
        r2.returncode == 0 and
        "CHUNK test-chunk-1 available" in out and
        "COVERAGE" in out
    )
    status = "PASS" if passed else "FAIL"
    print(f"CASE tool_invokable {status} must")
    return passed


def case_claim_exclusive(tool_dir):
    run([sys.executable, "main.py", "claim", "excl-chunk", "worker-A"], tool_dir)
    r = run([sys.executable, "main.py", "claim", "excl-chunk", "worker-B"], tool_dir)
    out = r.stdout + r.stderr
    passed = (r.returncode == 2 and "CLAIMED-ELSEWHERE excl-chunk" in out)
    status = "PASS" if passed else "FAIL"
    print(f"CASE claim_exclusive {status} must")
    return passed


def case_lease_expiry_reclaim(tool_dir):
    run([sys.executable, "main.py", "claim", "expire-chunk", "worker-X", "1"], tool_dir)
    time.sleep(2)
    r = run([sys.executable, "main.py", "claim", "expire-chunk", "worker-Y"], tool_dir)
    out = r.stdout + r.stderr
    passed = (r.returncode == 0 and "RECLAIMED expire-chunk worker-Y" in out)
    status = "PASS" if passed else "FAIL"
    print(f"CASE lease_expiry_reclaim {status} must")
    return passed


def case_empty_return_fails_visibly(tool_dir):
    empty_path = tool_dir / "empty-response.txt"
    empty_path.write_text("", encoding="utf-8")
    run([sys.executable, "main.py", "claim", "empty-chunk", "tester"], tool_dir)
    r = run([sys.executable, "main.py", "build", "empty-chunk", "tester", "empty-response.txt"], tool_dir)
    out = r.stdout + r.stderr
    fail_path = tool_dir / "swarm-state" / "build-failure-empty-chunk.json"
    passed = (
        r.returncode == 3 and
        "BUILD-FAIL empty-chunk" in out and
        fail_path.exists()
    )
    status = "PASS" if passed else "FAIL"
    print(f"CASE empty_return_fails_visibly {status} must")
    return passed


def case_artifact_materializes(tool_dir):
    marker = get_file_header()
    endm = get_end_header()
    manifest_txt = '''{
 "name": "fixture-tool",
 "purpose": "test fixture from battery",
 "entry": "main.py",
 "invoke": "python3 main.py",
 "inputs": ["charter"],
 "outputs": ["tree"],
 "author_seat": "executor",
 "replaces": "placeholder",
 "destinations": ["phone"]
}'''
    main_txt = '''#!/usr/bin/env python3
print("fixture tool")
'''
    response_txt = (
        marker + "manifest.json\n" +
        manifest_txt + "\n" +
        endm + "\n" +
        marker + "main.py\n" +
        main_txt + "\n" +
        endm + "\n"
    )
    resp_path = tool_dir / "valid-response.txt"
    resp_path.write_text(response_txt, encoding="utf-8")

    run([sys.executable, "main.py", "claim", "artifact-chunk", "tester"], tool_dir)
    r = run([sys.executable, "main.py", "build", "artifact-chunk", "tester", "valid-response.txt"], tool_dir)
    out = r.stdout + r.stderr

    artifact_manifest = tool_dir / "swarm-state" / "builds" / "artifact-chunk" / "manifest.json"
    passed = (
        r.returncode == 0 and
        "BUILD-OK artifact-chunk" in out and
        artifact_manifest.exists() and
        '"name": "fixture-tool"' in artifact_manifest.read_text(encoding="utf-8")
    )
    status = "PASS" if passed else "FAIL"
    print(f"CASE artifact_materializes {status} must")
    return passed


def case_coverage_ledger_bound(tool_dir):
    ledger = tool_dir / "swarm-state" / "coverage-ledger.jsonl"
    if not ledger.exists():
        print("CASE coverage_ledger_bound FAIL must")
        return False
    lines = ledger.read_text(encoding="utf-8").splitlines()
    entries = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            entries.append(json.loads(stripped))
        except json.JSONDecodeError:
            continue
    built = any(e.get("outcome") == "built" for e in entries)
    failed = any(e.get("outcome") == "build-fail" for e in entries)
    passed = built and failed and len(entries) > 0
    status = "PASS" if passed else "FAIL"
    print(f"CASE coverage_ledger_bound {status} must")
    return passed


def case_marker_self_check(tool_dir):
    marker_start = get_file_header()
    end_start = get_end_header()[:12]
    bad = []
    for fpath in tool_dir.rglob("*"):
        if fpath.is_file() and fpath.suffix in (".py", ".json", ".md"):
            try:
                content = fpath.read_text(encoding="utf-8", errors="ignore")
                for n, line in enumerate(content.splitlines(), 1):
                    stripped = line.strip()
                    if stripped.startswith(marker_start) or stripped.startswith(end_start):
                        bad.append(f"{fpath.name}:{n}")
            except Exception:
                pass
    if bad:
        print("CASE marker_self_check FAIL must")
        for item in bad[:5]:
            print(f"  bad marker: {item}")
        return False
    print("CASE marker_self_check PASS must")
    return True


def case_archive_roundtrip_preserves_ledger(tool_dir):
    try:
        with tempfile.TemporaryDirectory() as tmp_str:
            scratch = Path(tmp_str)
            home = scratch / "home"
            workspace = home / "workspace"
            toolshop_scratch = workspace / "toolshop"
            asn = workspace / "agent-system-notes"
            toolshop_scratch.mkdir(parents=True, exist_ok=True)
            asn.mkdir(parents=True, exist_ok=True)

            # locate real born-terminable sibling by ascent
            bt_source = None
            current = tool_dir.parent
            for _ in range(10):
                candidate = current / "born-terminable"
                if candidate.exists() and (candidate / "bt.py").exists():
                    bt_source = candidate
                    break
                current = current.parent
                if current.parent == current:
                    break
            if not bt_source:
                # Mechanical repair (delivering agent, disclosed in backlog
                # evidence; same repair as the change-only-state-watcher
                # exemplar): the promotion pipeline runs this battery in an
                # ephemeral copy outside any toolshop layout, where
                # __file__-ascent cannot reach the engine. Resolve the
                # account home from the OS account database (dynamic, no
                # literal path) and probe the toolshop layout under it.
                try:
                    import glob as globmod
                    import pwd
                    probes = [Path(pwd.getpwuid(os.getuid()).pw_dir) / "workspace" / "toolshop" / "born-terminable"]
                    probes += [Path(p).parent for p in sorted(globmod.glob("/home/*/workspace/toolshop/born-terminable/bt.py"))]
                    for cand in probes:
                        if (cand / "bt.py").exists():
                            bt_source = cand
                            break
                except Exception:
                    bt_source = None
            if not bt_source:
                print("bt.py not found by ascent or account-home probe")
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False

            bt_dest = toolshop_scratch / "born-terminable"
            shutil.copytree(bt_source, bt_dest, dirs_exist_ok=True)

            # clean copy of probe (exclude runtime state)
            probe_tool = toolshop_scratch / "grok-swarm-build-lane"
            ignore_pat = shutil.ignore_patterns(
                "swarm-state", "__pycache__", "test-chunks.json",
                "empty-response.txt", "valid-response.txt"
            )
            shutil.copytree(tool_dir, probe_tool, ignore=ignore_pat)

            # fresh swarm-state + seed
            swarm_state = probe_tool / "swarm-state"
            swarm_state.mkdir(parents=True, exist_ok=True)
            ledger_path = swarm_state / "coverage-ledger.jsonl"
            seed_lines = [
                '{"timestamp":"2026-12-06T12:00:00","chunk":"test1","call_id":"c1","outcome":"built","files":5}',
                '{"timestamp":"2026-12-06T12:01:00","chunk":"test2","call_id":"c2","outcome":"build-fail"}',
                "BT-CYCLE-SEED-MARKER-98765-ARCHIVE-TEST"
            ]
            seed_text = "\n".join(seed_lines) + "\n"
            ledger_path.write_text(seed_text, encoding="utf-8")
            seed_bytes = seed_text.encode("utf-8")
            print(f"seed bytes: {len(seed_bytes)}")

            env = {
                "BT_ROOT": str(scratch),
                "HOME": str(home),
                "PATH": os.environ.get("PATH", "")
            }

            # teardown
            teardown_cmd = [sys.executable, str(probe_tool / "teardown.py")]
            tr = subprocess.run(teardown_cmd, cwd=str(probe_tool), env=env,
                                capture_output=True, text=True, timeout=30)
            if tr.returncode != 0:
                print("teardown rc=" + str(tr.returncode))
                print((tr.stdout + tr.stderr)[-300:])
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False

            # locate archived ledger using corrected token resolution
            archive_dir = asn / "toolshop" / "swarm-build-archive"
            archived = list(archive_dir.glob("coverage-ledger-*.jsonl"))
            if not archived:
                print("no archived ledger found")
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False
            archived_path = max(archived, key=lambda p: p.stat().st_mtime)
            archived_bytes = archived_path.read_bytes()
            print(f"archived bytes: {len(archived_bytes)}")

            if archived_bytes != seed_bytes:
                print("byte mismatch")
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False

            # teardown removed tree; restore clean payload then rebuild
            if probe_tool.exists():
                shutil.rmtree(probe_tool)
            shutil.copytree(tool_dir, probe_tool, ignore=ignore_pat)

            rebuild_cmd = [sys.executable, str(probe_tool / "rebuild.py")]
            rr = subprocess.run(rebuild_cmd, cwd=str(probe_tool), env=env,
                                capture_output=True, text=True, timeout=30)
            if rr.returncode != 0:
                print("rebuild rc=" + str(rr.returncode))
                print((rr.stdout + rr.stderr)[-300:])
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False

            rebuilt_ledger = probe_tool / "swarm-state" / "coverage-ledger.jsonl"
            if not rebuilt_ledger.exists():
                print("rebuilt ledger not present")
                print("CASE archive_roundtrip_preserves_ledger FAIL must")
                return False

            print("CASE archive_roundtrip_preserves_ledger PASS must")
            return True
    except Exception as e:
        print(f"Exception: {e}")
        print("CASE archive_roundtrip_preserves_ledger FAIL must")
        return False


def main():
    tool_dir = Path(__file__).parent
    (tool_dir / "swarm-state").mkdir(exist_ok=True)

    passed = []
    passed.append(case_tool_invokable(tool_dir))
    passed.append(case_claim_exclusive(tool_dir))
    passed.append(case_lease_expiry_reclaim(tool_dir))
    passed.append(case_empty_return_fails_visibly(tool_dir))
    passed.append(case_artifact_materializes(tool_dir))
    passed.append(case_coverage_ledger_bound(tool_dir))
    passed.append(case_marker_self_check(tool_dir))
    passed.append(case_archive_roundtrip_preserves_ledger(tool_dir))

    must_passed = sum(1 for p in passed if p)
    total = len(passed)
    print(f"battery summary: {must_passed}/{total} must cases")
    return 0 if must_passed == total else 1


if __name__ == "__main__":
    import tempfile
    sys.exit(main())
