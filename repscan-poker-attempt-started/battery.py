#!/usr/bin/env python3
"""Battery for repscan-poker-attempt-started (CASE protocol).
Preserves the author battery's three behaviour tests.
"""
import json, subprocess, sys

def run(inp):
    r = subprocess.run(["python3", "main.py"], input=inp, capture_output=True, text=True, check=False)
    if r.returncode != 0: return {"battery_error": r.stderr.strip()}
    try: return json.loads(r.stdout.strip())
    except json.JSONDecodeError: return {"battery_error": "invalid_json_from_tool", "raw": r.stdout}

def t_started():
    out = run(json.dumps({"kind": "poker-activity", "subject": "poker-attempt-started",
                          "player_id": "user-7741", "table_id": 42,
                          "timestamp": "2026-12-05T14:30:00Z", "attempt_id": "att-9f3k2m"}))
    assert out.get("status") == "matched", f"got {out.get('status')}"
    assert out.get("fingerprint") == "1c8ec42c961160d6"
    assert out.get("destination") == "phone"
    assert out.get("payload", {}).get("player_id") == "user-7741"
    assert out.get("payload", {}).get("table_id") == 42
    assert out.get("payload", {}).get("attempt_id") == "att-9f3k2m"

def t_non_matching():
    out = run(json.dumps({"kind": "chat", "subject": "message-sent"}))
    assert out.get("status") == "no_match"

def t_malformed():
    out = run("not valid json at all")
    assert out.get("status") == "error"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("attempt-started-matched", t_started), case("non-matching-ignored", t_non_matching),
          case("malformed-json", t_malformed)]
    sys.exit(0 if all(ok) else 1)
