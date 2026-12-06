#!/usr/bin/env python3
"""Battery for repscan-util-seat-heartbeat-none (CASE protocol).
Preserves the author battery's two behaviour tests. The tool name and
subject identifier in the fixtures are the tool's structural identifiers.
"""
import json, subprocess, sys

def run_one(case_in):
    r = subprocess.run([sys.executable, "main.py"], input=json.dumps(case_in) + "\n",
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())

def t_match():
    out = run_one({"kind": "utilization-activity", "subject": "util-seat-heartbeat-none",
                   "fingerprint": "7e8062a1e49ae96e", "seat_id": "seat-xyz789",
                   "timestamp": "2026-12-05T14:30:00Z", "value": 0})
    assert out.get("category") == "no_heartbeat"
    assert out.get("processed_by") == "repscan-util-seat-heartbeat-none"
    assert out.get("fingerprint") == "7e8062a1e49ae96e"

def t_passthrough():
    out = run_one({"kind": "utilization-activity", "subject": "util-cpu-high",
                   "fingerprint": "a1b2c3d4e5f67890", "value": 87})
    assert out.get("subject") != "util-seat-heartbeat-none"
    assert "category" not in out

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("heartbeat-none-classified", t_match), case("unrelated-passthrough", t_passthrough)]
    sys.exit(0 if all(ok) else 1)
