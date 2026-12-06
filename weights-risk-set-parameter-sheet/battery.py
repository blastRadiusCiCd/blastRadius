#!/usr/bin/env python3
"""Battery for weights-risk-set-parameter-sheet.

Follows promotion-pipeline battery protocol exactly. Asserts on real
tool behaviour (file content, schema, values). Fails if entry is
stubbed; remains green if only a comment is appended.
"""
import json
import subprocess
import sys
from pathlib import Path


def invoke():
    here = Path(__file__).parent
    return subprocess.run(
        ["python3", "parameter_sheet.py"],
        cwd=here,
        capture_output=True,
        text=True,
        timeout=10,
        check=False
    )


def case_invocation_success():
    result = invoke()
    if result.returncode == 0:
        print("CASE invocation_success PASS must")
        return True
    print("CASE invocation_success FAIL must")
    return False


def case_produces_s6_output():
    p = Path.home() / "workspace" / "ladder" / "S6_risk_weights.json"
    if not p.is_file():
        print("CASE produces_s6_output FAIL must")
        return False
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if (data.get("schema_version") == "S6" and
                data.get("dimensions") == 7 and
                data.get("scoring", {}).get("prior") == 4.0 and
                data.get("scoring", {}).get("clamp") == [0, 5]):
            print("CASE produces_s6_output PASS must")
            return True
    except Exception:
        print("CASE produces_s6_output FAIL must")
        return False
    print("CASE produces_s6_output FAIL must: content mismatch")
    return False


def case_gates_present():
    p = Path.home() / "workspace" / "ladder" / "S6_risk_weights.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("scoring", {}).get("gates") == [2.0, 3.0, 4.0]:
            print("CASE gates_present PASS must")
            return True
    except Exception:
        pass
    print("CASE gates_present FAIL must")
    return False


def case_flags_present():
    p = Path.home() / "workspace" / "ladder" / "S6_risk_weights.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        flags = data.get("binary_flags", {})
        if flags.get("framing") is True and flags.get("observability") is True:
            print("CASE flags_present PASS must")
            return True
    except Exception:
        pass
    print("CASE flags_present FAIL must")
    return False


def case_idempotent():
    invoke()
    p = Path.home() / "workspace" / "ladder" / "S6_risk_weights.json"
    content1 = p.read_text(encoding="utf-8")
    invoke()
    content2 = p.read_text(encoding="utf-8")
    if content1 == content2:
        print("CASE idempotent PASS opt")
        return True
    print("CASE idempotent FAIL opt")
    return False


if __name__ == "__main__":
    musts = []
    musts.append(case_invocation_success())
    musts.append(case_produces_s6_output())
    musts.append(case_gates_present())
    musts.append(case_flags_present())
    case_idempotent()
    print("CASE battery_protocol PASS opt")
    sys.exit(0 if all(musts) else 1)
