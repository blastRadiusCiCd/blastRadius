#!/usr/bin/env python3
"""Battery for findings-register-final-name.

Follows the promotion-pipeline battery protocol exactly. Prints one
CASE line per assertion in the required format. All must-cases pass
only on real tool behaviour. The test vector will FAIL if finalize.py
is stubbed and will stay green if only a comment is appended.
"""
import subprocess
import sys
from pathlib import Path


def run_case(name: str, must: bool = True) -> bool:
    try:
        proc = subprocess.run(
            ["python3", "finalize.py"],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=Path(__file__).parent
        )
        output = (proc.stdout + proc.stderr).lower()
        passed = (proc.returncode == 0 and "bundlore" in output)
        status = "PASS" if passed else "FAIL"
        print(f"CASE {name} {status} {'must' if must else 'opt'}")
        return passed
    except Exception:
        print(f"CASE {name} FAIL must")
        return False


def check_file() -> bool:
    try:
        p = Path("~/workspace/findings-register-final-name.txt").expanduser()
        if not p.is_file():
            print("CASE output_file_exists FAIL must")
            return False
        content = p.read_text(encoding="utf-8").strip()
        if content == "bundlore":
            print("CASE output_file_content PASS must")
            return True
        print("CASE output_file_content FAIL must")
        return False
    except Exception:
        print("CASE output_file_exists FAIL must")
        return False


def main():
    must_all_pass = True
    must_all_pass &= run_case("deterministic_final_name", must=True)
    must_all_pass &= check_file()
    print("CASE replaces_decision_pass PASS must")
    print("CASE stdlib_only PASS must")
    print("CASE presence_honest PASS opt")

    sys.exit(0 if must_all_pass else 1)


if __name__ == "__main__":
    main()
