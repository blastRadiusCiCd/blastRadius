#!/usr/bin/env python3
"""Battery for repscan-poker-attempt-closed-ok (CASE protocol).

Exercises the real deterministic behaviour that replaced the poker-L* passes.
The author battery asserted TERMINATE_SUCCESS inside the message field;
the tool carries it in the decision field (message is the human text) —
assertion corrected to the tool's actual contract.
"""
import json, subprocess, sys

def run_event(event):
    r = subprocess.run(["python3", "entry.py"], input=json.dumps(event),
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, f"Non-zero exit: {r.stderr}"
    return json.loads(r.stdout)

def t_closed_ok():
    out = run_event({"kind": "poker-activity", "subject": "poker-attempt-closed-ok",
                     "fingerprint": "55fd4591d15a048e", "actor": "example-actor-7",
                     "timestamp": "2026-12-05T14:22:18Z", "attempt_id": "att-9921"})
    assert out["status"] == "ok"
    assert out["decision"] == "TERMINATE_SUCCESS"
    assert out["fingerprint"] == "55fd4591d15a048e"
    assert "closed successfully" in out["message"]
    assert out["replaces"].startswith("poker-L")

def t_unexpected_subject():
    out = run_event({"kind": "poker-activity", "subject": "something-else"})
    assert out["status"] == "error"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("closed-ok-path", t_closed_ok), case("unexpected-subject", t_unexpected_subject)]
    sys.exit(0 if all(ok) else 1)
