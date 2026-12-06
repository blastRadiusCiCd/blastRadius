#!/usr/bin/env python3
"""Battery for burst-process-demolition (CASE protocol).

Exercises real demolition behavior against a temporary mock workspace,
validating live-dependent rehome, trash movement, and registry update
without affecting the live system.

Layout note: demolish.py resolves the toolshop root as three parents
above its own location plus /toolshop, so the fixture places the
script copy three levels below a mock workspace root that holds the
mock toolshop tree.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def build_and_run():
    tmp = Path(tempfile.mkdtemp(prefix="burst-demolition-battery-"))
    ws = tmp / "ws"
    toolshop = ws / "toolshop"
    toolshop.mkdir(parents=True)

    seat_burst = toolshop / "seat-burst"
    seat_burst.mkdir()
    (seat_burst / "seat_burst.py").touch()
    (seat_burst / "pack_burst_return.py").touch()
    (seat_burst / "ollama_call.py").touch()   # live dependent

    relay = toolshop / "relay-burst-collect"
    relay.mkdir()
    (relay / "collector.py").touch()

    registry = {
        "seat-burst": {"kind": "process", "obsolete": True},
        "relay-burst-collect": {"kind": "relay"},
        "dispatcher": {"kind": "active"},
    }
    reg_path = toolshop / "REGISTRY.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")

    script_home = ws / "a" / "b" / "c"
    script_home.mkdir(parents=True)
    test_script = script_home / "demolish.py"
    shutil.copy2(Path(__file__).parent / "demolish.py", test_script)

    result = subprocess.run(
        [sys.executable, str(test_script)],
        cwd=ws, capture_output=True, text=True, check=False)
    report_path = ws / "demolition_report.json"
    report = json.loads(report_path.read_text()) if report_path.exists() else None
    cleaned = json.loads(reg_path.read_text()) if reg_path.exists() else None
    return tmp, ws, toolshop, result, report, cleaned


_STATE = {}


def setup_once():
    if "result" not in _STATE:
        tmp, ws, toolshop, result, report, cleaned = build_and_run()
        _STATE.update(tmp=tmp, ws=ws, toolshop=toolshop, result=result,
                      report=report, cleaned=cleaned)
    return _STATE


def case_demolition_completes():
    s = setup_once()
    assert s["result"].returncode == 0, \
        f"demolish.py rc={s['result'].returncode}: {s['result'].stderr}"
    assert s["report"] is not None, "demolition_report.json was not written"
    assert s["report"]["close_condition_met"] is True
    assert not (s["toolshop"] / "seat-burst").exists(), \
        "seat-burst tree was not moved to trash"
    assert not (s["toolshop"] / "relay-burst-collect").exists(), \
        "relay-burst-collect tree was not moved to trash"


def case_registry_cleaned():
    s = setup_once()
    assert s["cleaned"] is not None, "REGISTRY.json missing after demolition"
    assert "seat-burst" not in s["cleaned"], "Registry entry not removed"
    assert "relay-burst-collect" not in s["cleaned"], \
        "Registry entry not removed"
    assert "dispatcher" in s["cleaned"], "Unrelated registry entry removed"


def case_live_dependent_rehomed():
    s = setup_once()
    rehomed = s["toolshop"] / "dispatcher" / "delivery" / "ollama_call.py"
    assert rehomed.exists(), "live dependent ollama_call.py was not rehomed"
    assert s["report"] is not None
    assert "seat-burst/ollama_call.py" in s["report"]["excluded"]


CASES = [
    ("demolition-completes", case_demolition_completes),
    ("registry-cleaned", case_registry_cleaned),
    ("live-dependent-rehomed", case_live_dependent_rehomed),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
