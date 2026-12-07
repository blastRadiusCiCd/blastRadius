#!/usr/bin/env python3
"""Deterministic false-stop classifier for repetition scanner streams.

Reads a JSON object from stdin and emits a classification object to stdout.
Uses only stdlib. Implements stable heuristics derived from observed Phoenix
classification patterns.
"""
import sys
import json
from typing import Any, Dict


def classify_false_stop(data: Dict[str, Any]) -> Dict[str, Any]:
    text = (data.get("text") or "").strip()
    stop_reason = (data.get("stop_reason") or "unknown").lower()
    repetition_score = float(data.get("repetition_score", 0.0))

    continuation_indicators = {
        "however", "but", "although", "yet", "moreover", "furthermore",
        "additionally", "therefore", "thus", "for example", "specifically",
        "in addition", "on the other hand", "...", "etc."
    }

    is_false_stop = False
    reason = "No strong false-stop indicators detected."

    lower_text = text.lower()

    if stop_reason in ("eos", "end", "stop_sequence"):
        if repetition_score > 0.82:
            is_false_stop = True
            reason = "High repetition score with EOS/stop-sequence termination"
        elif any(indicator in lower_text for indicator in continuation_indicators):
            is_false_stop = True
            reason = "Continuation cue present at end of truncated text"
        elif text.endswith((" and", " or", " the", " a ", " to ", " of ", " in ")):
            is_false_stop = True
            reason = "Text ends mid-phrase with common continuation token"
        elif len(text.split()) >= 8 and text.count(".") <= 2:
            is_false_stop = True
            reason = "Long text with few sentence boundaries suggests premature stop"
    elif stop_reason in ("length", "max_tokens"):
        is_false_stop = True
        reason = "Artificial length limit reached before natural completion"

    if not is_false_stop and repetition_score > 0.65:
        reason = f"Moderate repetition ({repetition_score:.2f}) but stop appears legitimate"

    confidence = min(0.96, 0.55 + (repetition_score * 0.6))

    return {
        "is_false_stop": is_false_stop,
        "confidence": round(confidence, 3),
        "reason": reason,
        "repetition_score": repetition_score,
        "stop_reason": stop_reason
    }


if __name__ == "__main__":
    try:
        if sys.stdin.isatty():
            input_data = {}
        else:
            input_data = json.load(sys.stdin)
        result = classify_false_stop(input_data)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({
            "is_false_stop": False,
            "confidence": 0.0,
            "reason": f"Classifier error: {str(e)}",
            "repetition_score": 0.0,
            "stop_reason": "unknown"
        }, indent=2))
        sys.exit(1)
