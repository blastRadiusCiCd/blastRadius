#!/usr/bin/env python3
import subprocess
import sys

def main():
    cmd = ["python3", "main.py"]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
        )
        stdout = result.stdout.strip()
        expected = "CANARY-OK watcherfix-canary-std"

        if stdout == expected and result.returncode == 0 and not result.stderr.strip():
            print("CASE canary_output PASS must")
            print("CASE canary_exit_code PASS must")
        else:
            print("CASE canary_output FAIL must")
            if stdout != expected:
                print(f"  expected {expected!r} got {stdout!r}")
            if result.returncode != 0:
                print(f"  bad exit code {result.returncode}")
            sys.exit(1)
    except Exception as exc:
        print("CASE canary_output FAIL must")
        print(f"  invocation error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
