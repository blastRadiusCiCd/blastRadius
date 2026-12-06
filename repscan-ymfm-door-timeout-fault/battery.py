#!/usr/bin/env python3
"""Battery for repscan-ymfm-door-timeout-fault (CASE protocol).
Preserves the author battery's positive/negative tests.
"""
import json, subprocess, sys
from pathlib import Path

def run_tool(log):
    assert Path("entry.py").exists(), "entry.py not found"
    r = subprocess.run([sys.executable, "entry.py"], input=log, text=True,
                       capture_output=True, check=False)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

def t_positive():
    d = run_tool("[2026-12-04T08:15:22] kind=ymfm-activity subject=ymfm-door-timeout-fault fingerprint=725d33f172fbf765 door=front timeout=5200ms queue=L4\n")
    assert d["status"] == "detected"
    assert d["fingerprint"] == "725d33f172fbf765"
    assert "replaces" in d

def t_negative():
    d = run_tool("kind=ymfm-activity subject=some-other-event fingerprint=999999999999999999")
    assert d["status"] == "no_match"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("positive-detection", t_positive), case("negative-no-match", t_negative)]
    sys.exit(0 if all(ok) else 1)
