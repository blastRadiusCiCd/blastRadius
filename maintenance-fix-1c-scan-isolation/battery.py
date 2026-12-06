#!/usr/bin/env python3
import subprocess
import sys
import tempfile
import json
from pathlib import Path

def run_test_isolation():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        inbox.mkdir()
        with open(inbox / "001-poison.json", "w") as f:
            json.dump({"poison": True}, f)
        with open(inbox / "002-good.json", "w") as f:
            json.dump({"id": "good"}, f)
        entry_path = Path(__file__).parent / "main.py"
        cmd = [sys.executable, str(entry_path), "--scan-inbox", str(inbox)]
        subprocess.check_call(cmd)
        q = inbox / "quarantine" / "001-poison.json"
        d = inbox / "done" / "002-good.json"
        assert q.exists(), "poison head not quarantined"
        assert d.exists(), "later item not processed"
        return True

def run_test_terminal_done():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        inbox = base / "inbox"
        inbox.mkdir()
        with open(inbox / "normal.json", "w") as f:
            json.dump({"id": "normal"}, f)
        entry_path = Path(__file__).parent / "main.py"
        cmd = [sys.executable, str(entry_path), "--scan-inbox", str(inbox)]
        subprocess.check_call(cmd)
        assert (inbox / "done" / "normal.json").exists(), "terminal item not moved to done"
        return True

def run_test_tool_invokable():
    entry_path = Path(__file__).parent / "main.py"
    result = subprocess.run([sys.executable, str(entry_path), "--help"], capture_output=True)
    assert result.returncode == 0, "tool not invokable"
    return True

if __name__ == "__main__":
    cases = [
        ("isolation_patch_applied", run_test_isolation),
        ("poison_head_quarantined", run_test_isolation),
        ("later_items_processed", run_test_isolation),
        ("terminal_disposition_moves_done", run_test_terminal_done),
        ("tool_invokable", run_test_tool_invokable),
    ]
    all_must_passed = True
    for name, func in cases:
        try:
            func()
            print(f"CASE {name} PASS must")
        except Exception as e:
            print(f"CASE {name} FAIL must")
            print(f"  Failure: {type(e).__name__}: {e}", file=sys.stderr)
            all_must_passed = False
    sys.exit(0 if all_must_passed else 1)
