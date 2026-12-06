#!/usr/bin/env python3
"""Battery for repscan-tom-dispatch-transport-error (CASE protocol).
Preserves the author battery's behaviour test.
"""
import json, subprocess, sys

def t_resolution():
    rec = {"kind": "tom-activity", "subject": "tom-dispatch-transport-error",
           "fingerprint": "f69956958f1f60be",
           "details": "Connection reset during courier dispatch phase",
           "timestamp": "2026-12-05T14:22:10Z"}
    r = subprocess.run(["python3", "main.py"], input=json.dumps(rec),
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, f"non-zero exit: {r.stderr}"
    out = json.loads(r.stdout)
    assert out["action"] == "retry_dispatch"
    assert out["status"] == "resolved_deterministically"
    assert out["delay_seconds"] == 30
    assert out["destination"] == "phone"
    assert out["fingerprint"] == "f69956958f1f60be"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    sys.exit(0 if case("transport-error-resolution", t_resolution) else 1)
