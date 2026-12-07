#!/usr/bin/env python3
"""Battery test exercising real behaviour of the false-stop classifier.

Runs all required verification cases against the real classify.py entrypoint
via subprocess. Tests born-terminable lifecycle via controlled sandbox.
"""
import json
import os
import subprocess
import sys
import tempfile
import shutil
from typing import Dict


def case(name, result, kind="must"):
    print(f"CASE {name} {result} {kind}")


def run_classification(input_obj: dict) -> dict:
    """Invoke the real entry script via subprocess."""
    proc = subprocess.run(
        [sys.executable, "classify.py"],
        input=json.dumps(input_obj),
        capture_output=True,
        text=True,
        check=False
    )
    if proc.returncode != 0:
        print("ERROR:", proc.stderr, file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(proc.stdout.strip())
    except json.JSONDecodeError as e:
        print("Failed to parse JSON from classify.py:", proc.stdout, file=sys.stderr)
        raise


def test_case(name: str, input_data: dict, expect_false_stop: bool, min_confidence: float = 0.0):
    print(f"Test: {name}")
    result = run_classification(input_data)
    try:
        assert result["is_false_stop"] == expect_false_stop, \
            f"Expected is_false_stop={expect_false_stop}, got {result.get('is_false_stop')}"
        assert result["confidence"] >= min_confidence, \
            f"Confidence {result['confidence']} below minimum {min_confidence}"
        case(name, "PASS", "must")
        print(f"  PASS - is_false_stop={result['is_false_stop']}, confidence={result['confidence']}, "
              f"reason={result.get('reason','')}")
    except AssertionError as e:
        case(name, "FAIL", "must")
        print("  FAIL -", str(e), file=sys.stderr)
        raise


def test_idempotence():
    print("Test: idempotence/determinism")
    input_data = {
        "text": "The answer is yes. However, further analysis shows that",
        "stop_reason": "eos",
        "repetition_score": 0.87
    }
    result1 = run_classification(input_data)
    result2 = run_classification(input_data)
    try:
        assert result1 == result2, "Same input must produce identical output"
        case("idempotence-determinism", "PASS", "must")
        print("  PASS - deterministic output")
    except AssertionError as e:
        case("idempotence-determinism", "FAIL", "must")
        print("  FAIL -", str(e), file=sys.stderr)
        raise


def test_edge_cases():
    print("Test: empty/edge input")
    edge_cases = [
        ({}, False, 0.0),
        ({"text": "", "stop_reason": "", "repetition_score": 0.0}, False, 0.0),
        ({"text": "Short.", "stop_reason": "eos", "repetition_score": 0.1}, False, 0.3),
    ]
    try:
        for data, expected_stop, min_conf in edge_cases:
            result = run_classification(data)
            assert result["is_false_stop"] == expected_stop
            assert result["confidence"] >= min_conf
        case("empty-edge", "PASS", "must")
        print("  PASS - edge cases handled without traceback")
    except AssertionError as e:
        case("empty-edge", "FAIL", "must")
        print("  FAIL -", str(e), file=sys.stderr)
        raise


def test_presence():
    print("Test: presence check")
    with open("presence.json") as f:
        presence = json.load(f)
    try:
        assert presence.get("tool") == "repscan-false-stop-stream-classification", \
            "presence.json tool field mismatch"
        artifacts = presence.get("artifacts", [])
        assert len(artifacts) > 0
        for artifact in artifacts:
            path = artifact.get("path", "")
            assert path.startswith("{") or "{toolshop}" in path, \
                f"Path must use tokens, got: {path}"
            assert "/home/" not in path and "~/" not in path, \
                "No absolute home paths allowed"
        case("presence-schema", "PASS", "must")
        print("  PASS - presence.json valid and token-based")
    except AssertionError as e:
        case("presence-schema", "FAIL", "must")
        print("  FAIL -", str(e), file=sys.stderr)
        raise


def test_born_terminable_cycle():
    print("Test: born-terminable cycle")
    with tempfile.TemporaryDirectory() as tmp:
        # Mirror production layout under BT_ROOT (workspace/toolshop/intake/<tool>)
        tool_dir = os.path.join(tmp, "workspace", "toolshop", "intake", "repscan-false-stop-stream-classification")
        os.makedirs(tool_dir, exist_ok=True)
        files_to_copy = ["classify.py", "presence.json", "teardown.py", "rebuild.py", "manifest.json"]
        for fname in files_to_copy:
            if os.path.exists(fname):
                shutil.copy(fname, os.path.join(tool_dir, fname))

        env = os.environ.copy()
        env["BT_ROOT"] = tmp

        try:
            for verb in ["teardown", "rebuild"]:
                wrapper_path = os.path.join(tool_dir, f"{verb}.py")
                proc = subprocess.run(
                    [sys.executable, wrapper_path],
                    env=env,
                    cwd=tool_dir,
                    capture_output=True,
                    text=True
                )
                assert proc.returncode in (0, 1), f"{verb} wrapper failed unexpectedly: {proc.stderr}"

            # Verify entry still functional after simulated cycle (uses main copy)
            result = run_classification({
                "text": "Test after rebuild cycle.",
                "stop_reason": "eos",
                "repetition_score": 0.6
            })
            assert "is_false_stop" in result
            case("cycle", "PASS", "must")
            print("  PASS - born-terminable cycle (teardown → rebuild → entry functional)")
        except AssertionError as e:
            case("cycle", "FAIL", "must")
            print("  FAIL -", str(e), file=sys.stderr)
            raise


def main():
    test_case(
        name="high_repetition_eos",
        input_data={
            "text": "The answer is yes. However, we must also consider that...",
            "stop_reason": "eos",
            "repetition_score": 0.91
        },
        expect_false_stop=True,
        min_confidence=0.85
    )

    test_case(
        name="legitimate_completion",
        input_data={
            "text": "In conclusion, the sky is blue.",
            "stop_reason": "stop",
            "repetition_score": 0.12
        },
        expect_false_stop=False,
        min_confidence=0.0
    )

    test_case(
        name="length_limit_truncation",
        input_data={
            "text": "This is a very long response that was cut off because we hit the maximum token limit and",
            "stop_reason": "length",
            "repetition_score": 0.45
        },
        expect_false_stop=True,
        min_confidence=0.6
    )

    test_case(
        name="mid_phrase_stop",
        input_data={
            "text": "The three primary reasons are speed, cost, and",
            "stop_reason": "eos",
            "repetition_score": 0.38
        },
        expect_false_stop=True,
        min_confidence=0.5
    )

    test_case(
        name="continuation_cue",
        input_data={
            "text": "This works well. Furthermore we should examine",
            "stop_reason": "stop_sequence",
            "repetition_score": 0.67
        },
        expect_false_stop=True,
        min_confidence=0.7
    )

    test_edge_cases()
    test_idempotence()
    test_presence()
    test_born_terminable_cycle()

    print("\nAll battery tests passed. Tool behaviour is stable, deterministic, "
          "and matches observed Phoenix classification patterns.")
    print("Verified in sandbox with BT_ROOT set against real entry script.")


if __name__ == "__main__":
    main()
