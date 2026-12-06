#!/usr/bin/env python3
"""Battery for repscan-tool-landing-register-check (CASE protocol).
Preserves the author battery's three behaviour tests.
"""
import json, subprocess, sys
from pathlib import Path

def run_tool(tool_name, landing_hash=None):
    cmd = [sys.executable, "entry.py", "--tool-name", tool_name]
    if landing_hash: cmd.extend(["--landing-hash", landing_hash])
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return json.loads(r.stdout)

def t_unregistered():
    res = run_tool("nonexistent-tool-xyz-12345")
    assert not res["registered"]
    assert "not registered" in res["message"].lower()
    assert res["confidence"] >= 80

def t_registry_absent():
    registry = Path.home()/".toolshop"/"registered_landings.json"
    backup = registry.with_suffix(".bak")
    moved = False
    if registry.exists(): registry.rename(backup); moved = True
    try:
        res = run_tool("any-tool")
        assert not res["registered"]
        assert "Registry not found" in res["message"]
    finally:
        if moved and backup.exists(): backup.rename(registry)

def t_structure():
    res = run_tool("test-tool")
    required = {"registered", "message", "confidence"}
    assert required.issubset(res.keys())
    assert isinstance(res["registered"], bool)
    assert isinstance(res["message"], str)
    assert isinstance(res["confidence"], int)

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("unregistered-tool", t_unregistered), case("registry-absent-resilience", t_registry_absent),
          case("output-structure", t_structure)]
    sys.exit(0 if all(ok) else 1)
