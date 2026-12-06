#!/usr/bin/env python3
"""Battery for repscan-tom-dispatch-ok (CASE protocol).
Preserves the author battery's behaviour test; python -> sys.executable
(this VM has no `python`); temp files cleaned in finally.
"""
import json, subprocess, sys
from pathlib import Path

def run_tool(event, tag):
    inf = Path(f"battery_input_{tag}.json"); outf = Path(f"battery_result_{tag}.json")
    try:
        inf.write_text(json.dumps(event, indent=2))
        subprocess.run([sys.executable, "main.py", str(inf), str(outf)],
                       capture_output=True, text=True, check=True)
        return json.loads(outf.read_text())
    finally:
        inf.unlink(missing_ok=True); outf.unlink(missing_ok=True)

def t_ok():
    out = run_tool({"kind": "tom-activity", "subject": "tom-dispatch-ok", "courier_id": "L69",
                    "timestamp": "2026-11-29T14:22:01Z", "fingerprint": "743b036cd4532cdb",
                    "payload": {"status": "dispatched"}}, "ok")
    assert out["status"] == "ok", f"Expected ok, got {out['status']}"
    assert out["fingerprint"] == "743b036cd4532cdb"
    assert out["scanner"] == "repscan-tom-dispatch-ok"
    assert "dispatch_confirmed" in out["action"]

def t_mismatch():
    out = run_tool({"kind": "tom-activity", "subject": "tom-dispatch-error"}, "mm")
    assert out["status"] == "mismatch"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("dispatch-ok-validated", t_ok), case("wrong-subject-mismatch", t_mismatch)]
    sys.exit(0 if all(ok) else 1)
