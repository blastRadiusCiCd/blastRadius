#!/usr/bin/env python3
"""
Battery test for all-agents-index-duties tool.

Exercises the real transformation behavior against synthetic charters
containing embedded duty text and confirms they are reduced to index pointers.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_transform_charter_with_duty_text():
    charter_content = """# Test Agent Charter
Actor: GROK

You are a world-class technical author. You must follow the stamping rule, check-pairing rule, and no-fallback rule at all times.
Your functions are assigned in the function index. Routes are in the routing index.

## Rules
- Always be precise
- Never invent information

TASK DIRECTIVE: Produce perfect output.
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        in_file = tmp / "test-charter.md"
        in_file.write_text(charter_content)

        result = subprocess.run(
            ["python3", "enforce.py", "--charter", str(in_file), "--output-dir", str(tmp)],
            capture_output=True,
            text=True,
            check=False
        )

        assert result.returncode == 0, f"Tool failed: {result.stderr}"

        transformed = (tmp / "test-charter.md").read_text()
        assert "Read your RULES (stamping rule" in transformed
        assert "Read your FUNCTION assignments" in transformed
        assert "Read your ROUTES from the routing index" in transformed
        assert "You are a world-class technical author" not in transformed
        # The embedded duty sentence must be gone. (The pointer text the
        # tool substitutes legitimately names the rules it points at, so
        # the bare rule-name list cannot be the assertion target.)
        assert "You must follow the stamping rule, check-pairing rule, " \
               "and no-fallback rule at all times" not in transformed

        report = json.loads((tmp / "validation-report.json").read_text())
        assert report["summary"]["zero_embedded_duty_text"] is False
        assert report["summary"]["transformed"] > 0

CASES = [
    ("transform-charter-with-duty-text", test_transform_charter_with_duty_text),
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
