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
    try:
        test_corrects_19_11_order()
        print("CASE transform-1911-to-r-default-p PASS must")
    except Exception:
        print("CASE transform-1911-to-r-default-p FAIL must")
        sys.exit(1)
    try:
        test_idempotent_on_correct_input()
        print("CASE idempotent-on-correct-ladder PASS must")
    except Exception:
        print("CASE idempotent-on-correct-ladder FAIL must")
        sys.exit(1)
    print("\nAll battery tests passed. Tool behaviour verified.")


if __name__ == "__main__":
    main()
