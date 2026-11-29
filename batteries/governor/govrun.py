#!/usr/bin/env python3
"""Governor check runner.

Runs every check module in a checks directory against one
package folder. A check module defines check(pkg_dir) and
returns (passed: bool, evidence: str). The runner prints one
line per check and a summary. In shadow mode it evaluates
and logs but always exits 0 (it changes nothing); otherwise
it exits 1 when any check fails.

Usage: govrun.py --checks DIR --package DIR [--shadow]
"""
import argparse, importlib.util, os, sys

def load_checks(checks_dir):
    mods = []
    for name in sorted(os.listdir(checks_dir)):
        if name.startswith("check_") and name.endswith(".py"):
            path = os.path.join(checks_dir, name)
            spec = importlib.util.spec_from_file_location(name[:-3], path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mods.append((name[:-3], mod))
    return mods

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checks", required=True)
    ap.add_argument("--package", required=True)
    ap.add_argument("--shadow", action="store_true")
    a = ap.parse_args()
    results = []
    for cid, mod in load_checks(a.checks):
        try:
            ok, evidence = mod.check(a.package)
        except Exception as e:
            ok, evidence = False, f"check errored: {e}"
        results.append((cid, ok))
        print(f"CHECK {cid} {'PASS' if ok else 'FAIL'} {evidence}")
    passed = sum(1 for _c, ok in results if ok)
    mode = " SHADOW" if a.shadow else ""
    print(f"GOVERNOR{mode}: {passed}/{len(results)} passed")
    if a.shadow:
        return 0
    return 0 if passed == len(results) else 1

if __name__ == "__main__":
    sys.exit(main())
