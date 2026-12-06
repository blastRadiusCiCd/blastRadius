#!/usr/bin/env python3
"""
Battery for weights-fix-route-hint-ladder.

Exercises the real behaviour of the W-FIX-3 route_hint ladder correction.
"""
import json
import subprocess
import sys
from pathlib import Path


def run_tool(input_data: dict) -> dict:
    """Run main.py with the given input and return parsed JSON output."""
    result = subprocess.run(
        [sys.executable, "main.py"],
        input=json.dumps(input_data),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def test_corrects_19_11_order():
    """Verify incorrect 19:11 ordering is replaced by R-default-P."""
    test_input = {
        "name": "test-ladder",
        "constraints": {
            "route_hint_ladder": "19:11",
            "other_constraint": "value"
        },
        "classes": ["phoenix-only-a", "phoenix-only-b"],
        "metadata": {}
    }

    output = run_tool(test_input)

    assert output["constraints"]["route_hint_ladder"] == "R-default-P", \
        f"Expected R-default-P, got {output['constraints'].get('route_hint_ladder')}"
    assert output["constraints"]["route_hint_order"] == ["tools", "free", "grok", "phoenix-last"]
    assert output["metadata"]["s1_s10_recorded"] is True
    assert output["metadata"]["fix_applied"] == "W-FIX-3"
    assert "4 capped phoenix-only classes" in output["notes"]
    print("✓ Correctly transforms 19:11 into R-default-P")


def test_idempotent_on_correct_input():
    """Already-correct input must remain correct (idempotency)."""
    test_input = {
        "constraints": {
            "route_hint_ladder": "R-default-P",
            "route_hint_order": ["tools", "free", "grok", "phoenix-last"]
        },
        "metadata": {}
    }

    output = run_tool(test_input)
    assert output["constraints"]["route_hint_ladder"] == "R-default-P"
    assert output["metadata"]["s1_s10_recorded"] is True
    print("✓ Idempotent on already-correct ladder")


def main():
    print("Running battery for weights-fix-route-hint-ladder...")
    test_corrects_19_11_order()
    test_idempotent_on_correct_input()
    print("\nAll battery tests passed. Tool behaviour verified.")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("corrects-19-11-order", lambda: (test_corrects_19_11_order())),
    ("idempotent-on-correct", lambda: (test_idempotent_on_correct_input())),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
