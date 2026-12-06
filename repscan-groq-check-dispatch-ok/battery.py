#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def invoke_entry(input_obj):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(input_obj, f, indent=2)
            tmp = f.name

        proc = subprocess.run(
            ["python3", "entry.py", tmp],
            capture_output=True,
            text=True,
            timeout=10
        )
        # Entry emits a JSON verdict on stdout even for validation
        # failures (status=failed, exit 1); parse it regardless of rc
        # so the invalid-kind case can assert on the real verdict.
        try:
            return json.loads(proc.stdout.strip()), None
        except Exception:
            return None, "non-json output"
    finally:
        if tmp and Path(tmp).exists():
            Path(tmp).unlink()


def case_valid_dispatch():
    payload = {
        "kind": "checker-activity",
        "subject": "groq-check-dispatch-ok",
        "fingerprint": "3391cd57163baff3",
        "payload": {
            "model": "groq/llama3-70b-8192",
            "prompt_tokens": 142,
            "completion_tokens": 67
        },
        "timestamp": "2026-12-05T10:00:00Z"
    }
    result, err = invoke_entry(payload)
    if result is None or result.get("status") != "ok" or result.get("subject") != "groq-check-dispatch-ok":
        print("CASE valid-dispatch FAIL must")
        return False
    print("CASE valid-dispatch PASS must")
    return True


def case_invalid_kind():
    payload = {
        "kind": "wrong-kind",
        "subject": "groq-check-dispatch-ok"
    }
    result, err = invoke_entry(payload)
    if result is None or result.get("status") != "failed":
        print("CASE invalid-kind FAIL must")
        return False
    print("CASE invalid-kind PASS must")
    return True


def case_log_written():
    log_path = Path.home() / "workspace" / "logs" / "repscan-groq-check-dispatch-ok.log"
    if not log_path.exists():
        print("CASE log-written FAIL must")
        return False
    content = log_path.read_text(encoding="utf-8")
    if "3391cd57163baff3" not in content or '"status": "ok"' not in content:
        print("CASE log-written FAIL must")
        return False
    print("CASE log-written PASS must")
    return True


def main():
    must_cases = [
        case_valid_dispatch(),
        case_invalid_kind(),
        case_log_written()
    ]
    if all(must_cases):
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
