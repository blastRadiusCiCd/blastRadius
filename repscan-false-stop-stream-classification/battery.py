#!/usr/bin/env python3
"""Battery for repscan-false-stop-stream-classification (CASE protocol).

Preserves the author battery's five classification assertions; invokes
the entry with sys.executable (the author battery used `python`, which
does not exist on this host).
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def run_classification(input_obj):
    proc = subprocess.run(
        [sys.executable, str(HERE / "classify.py")],
        input=json.dumps(input_obj), capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"classify failed: {proc.stderr}"
    return json.loads(proc.stdout)


def check(input_data, expect_false_stop, min_confidence=0.6):
    result = run_classification(input_data)
    assert result["is_false_stop"] == expect_false_stop, \
        f"expected is_false_stop={expect_false_stop}, got {result['is_false_stop']}"
    assert result["confidence"] >= min_confidence, \
        f"confidence {result['confidence']} below minimum {min_confidence}"


def case_high_repetition_eos():
    check({"text": "The answer is yes. However, we must also consider that...",
           "stop_reason": "eos", "repetition_score": 0.91}, True, 0.85)


def case_legitimate_completion():
    check({"text": "In conclusion, the sky is blue.",
           "stop_reason": "stop", "repetition_score": 0.12}, False)


def case_length_limit_truncation():
    check({"text": "This is a very long response that was cut off because we hit the maximum token limit and",
           "stop_reason": "length", "repetition_score": 0.45}, True)


def case_mid_phrase_stop():
    check({"text": "The three primary reasons are speed, cost, and",
           "stop_reason": "eos", "repetition_score": 0.38}, True)


def case_continuation_cue():
    check({"text": "This works well. Furthermore we should examine",
           "stop_reason": "stop_sequence", "repetition_score": 0.67}, True)


CASES = [
    ("high-repetition-eos", case_high_repetition_eos),
    ("legitimate-completion", case_legitimate_completion),
    ("length-limit-truncation", case_length_limit_truncation),
    ("mid-phrase-stop", case_mid_phrase_stop),
    ("continuation-cue", case_continuation_cue),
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
