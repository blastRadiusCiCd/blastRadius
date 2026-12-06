#!/usr/bin/env python3
"""fingerprint gate with scoping amendment.

Reads a candidate record on stdin (JSON). Decides fingerprint stage
outcome according to declared bound_class. Phone-side-internal
candidates pass even when internal prose carries prohibited terms.
Work-bound candidates (including undeclared) are gated HARD.
"""
import json
import sys


def decide(candidate):
    bound = candidate.get("bound_class")
    has_hits = bool(candidate.get("fingerprint_hits", False))

    if not bound or bound not in ("work-bound", "phone-side-internal"):
        bound = "work-bound"

    if bound == "phone-side-internal":
        verdict = "PASS"
        reason = ("phone-side-internal candidate; internal prose hits "
                  "exempt under scoping rule")
    else:
        if has_hits:
            verdict = "REJECT"
            reason = ("HARD fingerprint hit on work-bound candidate")
        else:
            verdict = "PASS"
            reason = "no hits"

    return {
        "verdict": verdict,
        "reason": reason,
        "bound_class_applied": bound,
        "hits_detected": has_hits
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print(__doc__)
        return 0

    try:
        candidate = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"verdict": "REJECT", "reason": "invalid JSON input"}))
        return 1

    result = decide(candidate)
    print(json.dumps(result, indent=2))

    return 1 if result["verdict"] == "REJECT" else 0


if __name__ == "__main__":
    sys.exit(main())
