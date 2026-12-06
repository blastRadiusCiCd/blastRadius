#!/usr/bin/env python3
"""
Battery test for repscan-flare-sanitize-call (CASE protocol).

Exercises the real sanitization and fingerprinting behaviour: control
characters and whitespace are normalized, the fingerprint is the stable
sha256 prefix of the sanitized text, and repeated runs are deterministic.
"""

import subprocess
import json
import sys
from hashlib import sha256
from pathlib import Path
from typing import Dict, Any


def run_entry(payload: str) -> Dict[str, Any]:
    """Run the entry script with the given payload."""
    entry_path = Path(__file__).parent / "entry.py"
    proc = subprocess.run(
        [sys.executable, str(entry_path)],
        input=json.dumps({"payload": payload}),
        capture_output=True,
        text=True,
        check=False
    )
    assert proc.returncode == 0, f"entry rc={proc.returncode}: {proc.stderr}"
    return json.loads(proc.stdout.strip())


def check_result(payload: str) -> Dict[str, Any]:
    result = run_entry(payload)
    assert result.get("status") == "ok", f"status not ok: {result}"
    sanitized = result.get("sanitized")
    assert isinstance(sanitized, str), "sanitized missing"
    assert all(ord(c) >= 0x20 for c in sanitized), "control char survived"
    assert "  " not in sanitized, "whitespace not collapsed"
    assert sanitized == sanitized.strip(), "not stripped"
    expect_fp = sha256(sanitized.encode("utf-8")).hexdigest()[:16]
    assert result.get("fingerprint") == expect_fp, (
        f"fingerprint {result.get('fingerprint')} != sha256 prefix {expect_fp}")
    return result


def test_control_chars():
    r = check_result("User message with\nnewlines,\ttabs, and invalid\x00control chars.")
    assert "\x00" not in r["sanitized"] and "\n" not in r["sanitized"]


def test_markup_payload():
    r = check_result("Potential <script>alert('xss')</script> injection attempt")
    assert r["sanitized"].startswith("Potential <script>")


def test_whitespace_collapse():
    r = check_result("   Excessive    whitespace   at   start   and   end   ")
    assert r["sanitized"] == "Excessive whitespace at start and end"


def test_deterministic_fingerprint():
    payload = "A very long payload that should still produce a stable fingerprint even after normalization of whitespace and control characters."
    r1 = check_result(payload)
    r2 = check_result(payload)
    assert r1["fingerprint"] == r2["fingerprint"]
    assert r1["sanitized"] == r2["sanitized"]


CASES = [
    ("control-chars", test_control_chars),
    ("markup-payload", test_markup_payload),
    ("whitespace-collapse", test_whitespace_collapse),
    ("deterministic-fingerprint", test_deterministic_fingerprint),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in CASES:
        try:
            _fn()
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if _failed else 0)
