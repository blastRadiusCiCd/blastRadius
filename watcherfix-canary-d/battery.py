#!/usr/bin/env python3
import subprocess
import sys

def main():
    cmd = ["python3", "main.py"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        output = result.stdout.strip()
        rc = result.returncode
        expected = "CANARY-OK watcherfix-canary-d"
        if output == expected and rc == 0:
            print("CASE output PASS must")
            print("CASE exit-code PASS must")
            sys.exit(0)
        else:
            print("CASE output FAIL must")
            print("CASE exit-code FAIL must")
            if output != expected:
                print(f"  got: {repr(output)}")
            if rc != 0:
                print(f"  rc: {rc}")
            sys.exit(1)
    except Exception as e:
        print("CASE output FAIL must")
        print("CASE exit-code FAIL must")
        print(f"  error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
