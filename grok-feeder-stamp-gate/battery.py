#!/usr/bin/env python3
"""Battery for the stamp gate.
Follows promotion-pipeline battery protocol. Asserts real behaviour of
main.py. Must-cases fail if the entry points are stubbed and stay green
under cosmetic mutation."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import main

def run_case(name, func, must=True):
    try:
        success = func()
        status = "PASS" if success else "FAIL"
        print(f"CASE {name} {status} {'must' if must else 'opt'}")
        if not success:
            print("--- last output captured above ---")
        return success
    except Exception as e:
        print(f"CASE {name} FAIL {'must' if must else 'opt'}")
        print(f"Exception: {e}")
        return False

def test_stamped_accepted():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        manifest = {
            "id": "t1", "order_ref": "WRK:00000048",
            "work_type_id": "idx:000000bb", "kind": "test"
        }
        fpath = inbox / "stamped.json"
        fpath.write_text(json.dumps(manifest))
        calls = [0]
        def stub(p):
            calls[0] += 1
            return True
        report = main.gate_inbox(inbox, refused, logf, process=stub)
        log_text = logf.read_text() if logf.exists() else ""
        return (
            len(report.get("accepted", [])) == 1 and
            report["accepted"][0] == "stamped.json" and
            len(report.get("refused", [])) == 0 and
            calls[0] == 1 and
            fpath.exists() and
            "REFUSED" not in log_text
        )

def test_stamped_nested_accepted():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        manifest = {
            "id": "t2", "kind": "test",
            "stamp": {"order_ref": "WRK:00000049", "work_type_id": "idx:000000bc"}
        }
        fpath = inbox / "nested.json"
        fpath.write_text(json.dumps(manifest))
        calls = [0]
        def stub(p):
            calls[0] += 1
            return True
        report = main.gate_inbox(inbox, refused, logf, process=stub)
        return (
            len(report.get("accepted", [])) == 1 and
            report["accepted"][0] == "nested.json" and
            len(report.get("refused", [])) == 0 and
            calls[0] == 1 and
            fpath.exists()
        )

def test_unstamped_refused_before_any_call():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        manifest = {"id": "t3", "kind": "test"}
        fpath = inbox / "unstamped.json"
        fpath.write_text(json.dumps(manifest))
        calls = [0]
        def stub(p):
            calls[0] += 1
            return True
        report = main.gate_inbox(inbox, refused, logf, process=stub)
        log_text = logf.read_text() if logf.exists() else ""
        moved = (refused / "unstamped.json").exists()
        return (
            len(report.get("accepted", [])) == 0 and
            len(report.get("refused", [])) == 1 and
            report["refused"][0] == "unstamped.json" and
            calls[0] == 0 and
            moved and
            "REFUSED unstamped.json" in log_text and
            "order_ref" in log_text.lower()
        )

def test_malformed_stamp_refused():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        m1 = {"id": "t4", "stamp": {"order_ref": "WRK:1", "work_type_id": ""}}
        m2 = {"id": "t5", "stamp": "not-an-object"}
        (inbox / "mal1.json").write_text(json.dumps(m1))
        (inbox / "mal2.json").write_text(json.dumps(m2))
        calls = [0]
        def stub(p):
            calls[0] += 1
            return True
        report = main.gate_inbox(inbox, refused, logf, process=stub)
        log_text = logf.read_text() if logf.exists() else ""
        return (
            len(report.get("accepted", [])) == 0 and
            len(report.get("refused", [])) == 2 and
            calls[0] == 0 and
            "mal1.json" in log_text and
            "mal2.json" in log_text and
            "stamp" in log_text.lower()
        )

def test_unparseable_refused():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        fpath = inbox / "bad.json"
        fpath.write_text("{this is not json")
        calls = [0]
        def stub(p):
            calls[0] += 1
            return True
        report = main.gate_inbox(inbox, refused, logf, process=stub)
        log_text = logf.read_text() if logf.exists() else ""
        moved = (refused / "bad.json").exists()
        return (
            len(report.get("accepted", [])) == 0 and
            len(report.get("refused", [])) == 1 and
            calls[0] == 0 and
            moved and
            "unparseable manifest" in log_text
        )

def test_cli_end_to_end():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        refused = base / "refused"
        logf = base / "gate.log"
        inbox.mkdir()
        refused.mkdir()
        good = {"id": "g1", "order_ref": "WRK:100", "work_type_id": "idx:100"}
        bad = {"id": "b1", "kind": "test"}
        (inbox / "good.json").write_text(json.dumps(good))
        (inbox / "bad.json").write_text(json.dumps(bad))
        cmd = [
            sys.executable, "main.py",
            "--inbox", str(inbox),
            "--refused", str(refused),
            "--log", str(logf)
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=Path(__file__).parent
        )
        output = result.stdout + result.stderr
        moved = (refused / "bad.json").exists()
        still_there = (inbox / "good.json").exists()
        return (
            result.returncode == 0 and
            "ACCEPTED good.json" in output and
            "REFUSED bad.json" in output and
            moved and
            still_there
        )

def run_battery():
    passed = []
    passed.append(run_case("stamped_accepted", test_stamped_accepted))
    passed.append(run_case("stamped_nested_accepted", test_stamped_nested_accepted))
    passed.append(run_case("unstamped_refused_before_any_call", test_unstamped_refused_before_any_call))
    passed.append(run_case("malformed_stamp_refused", test_malformed_stamp_refused))
    passed.append(run_case("unparseable_refused", test_unparseable_refused))
    passed.append(run_case("cli_end_to_end", test_cli_end_to_end))
    if all(passed):
        sys.exit(0)
    sys.exit(1)

if __name__ == "__main__":
    run_battery()
