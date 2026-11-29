#!/usr/bin/env python3
"""FORGE repo hygiene job: every payload under jobs/ must compile
and every dispatch spec under dispatch/ must parse as JSON with the
two required keys. Zero-risk: reads only this repo checkout.
"""
import json
import os
import py_compile
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    bad = 0
    jobs_dir = os.path.join(ROOT, "jobs")
    for name in sorted(os.listdir(jobs_dir)):
        if name.endswith(".py"):
            path = os.path.join(jobs_dir, name)
            try:
                py_compile.compile(path, doraise=True)
                print(f"compile OK: jobs/{name}")
            except py_compile.PyCompileError as exc:
                print(f"compile FAIL: jobs/{name}: {exc}")
                bad += 1
    disp = os.path.join(ROOT, "dispatch")
    if os.path.isdir(disp):
        for name in sorted(os.listdir(disp)):
            if name.endswith(".json"):
                try:
                    with open(os.path.join(disp, name),
                              encoding="utf-8") as fh:
                        spec = json.load(fh)
                    assert "job_id" in spec and "script" in spec
                    print(f"dispatch OK: dispatch/{name}")
                except Exception as exc:
                    print(f"dispatch FAIL: dispatch/{name}: {exc}")
                    bad += 1
    print(f"RESULT hygiene: {'PASS' if bad == 0 else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
