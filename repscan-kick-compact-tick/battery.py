#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-kick-compact-tick."""

import subprocess
import json
import sys


def test_real_behaviour() -> int:
    test_event = {
        "type": "kickrunner-activity",
        "subject": "kick-compact-tick",
        "target": "archive-20261129",
        "reason": "19 occurrences detected",
        "fingerprint": "97a8fc3a8f32afeb"
    }

    try:
        result = subprocess.run(
            [sys.executable, "entry.py"],
            input=json.dumps(test_event),
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )

        output = json.loads(result.stdout.strip())

        assert output["status"] == "success", f"Bad status: {output.get('status')}"
        assert "compacted and ticked" in output["message"].lower()
        assert output["target"] == "archive-20261129"
        assert output["fingerprint"] == "97a8fc3a8f32afeb"

        print("✓ Battery test passed")
        print(json.dumps(output, indent=2))
        return 0

    except subprocess.CalledProcessError as e:
        print("✗ Process error:", e.stderr)
        return 1
    except AssertionError as e:
        print("✗ Assertion failed:", e)
        print("Output was:", result.stdout if 'result' in locals() else "(no output)")
        return 1
    except Exception as e:
        print("✗ Unexpected error:", e)
        return 1


def _r2_wrap(fn):
    r = fn()
    if isinstance(r, int) and r != 0:
        raise AssertionError(f"case returned {r}")

def _r2_unittest(cls, method):
    inst = cls(method)
    inst.setUp()
    try:
        getattr(inst, method)()
    finally:
        inst.tearDown()

CASES = [
    ("real_behaviour", lambda: test_real_behaviour())
]

if __name__ == "__main__":
    failed = 0
    for _name, _fn in CASES:
        try:
            _r2_wrap(_fn)
        except SystemExit as e:
            if e.code in (0, None):
                print(f"CASE {_name} PASS must")
            else:
                failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {e.code}")
        except Exception as e:
            failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {_name} PASS must")
    sys.exit(1 if failed else 0)

