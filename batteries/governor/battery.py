#!/usr/bin/env python3
"""Governor battery: fixture packages with known expected
verdicts per check. The harness must reproduce every
expectation, and shadow mode must never gate.

SCOPE (ARCH-000087, Option B - deliberately scoped
battery): this battery covers ONLY the five checks in
SUBSET below. It stages those five modules into a
standalone subset directory and runs govrun against that
directory, so extra check modules present in a repo's
checks/ folder cannot enter the verdicts dict and break
the expectations. Excluded by name - work-side GOV-100
Phase 2 checks, NOT covered by this battery's score:
check_killswitch_tested.py,
check_least_privilege_executor.py,
check_no_phi_pii_patterns.py,
check_battery_present_and_passing.py,
check_aql_event_traceability.py."""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "govrun.py")
CHECKS = os.path.join(HERE, "checks")
SUBSET = ["check_approval", "check_envelope", "check_paths",
          "check_pins", "check_inventory"]
EXCLUDED = ["check_killswitch_tested.py",
            "check_least_privilege_executor.py",
            "check_no_phi_pii_patterns.py",
            "check_battery_present_and_passing.py",
            "check_aql_event_traceability.py"]

def find_validator():
    env = os.environ.get("VALIDATOR_PATH")
    if env and os.path.isfile(env):
        return env
    for cand in (os.path.join(HERE, "..", "validator",
                              "validate_package.py"),
                 os.path.join(HERE, "..", "..", "validator",
                              "validate_package.py")):
        p = os.path.normpath(cand)
        if os.path.isfile(p):
            return p
    return None

def build_subset(root):
    d = os.path.join(root, "checks-subset")
    os.makedirs(d)
    for name in SUBSET:
        shutil.copyfile(os.path.join(CHECKS, name + ".py"),
                        os.path.join(d, name + ".py"))
    return d
BASE = {"kind": "code", "route": "pen-crossing", "risk": "R1",
        "created": "2026-11-27T19:05:00-06:00", "payload": {}}
ALLPASS = {"check_approval": True, "check_envelope": True,
           "check_paths": True, "check_pins": True,
           "check_inventory": True}

def mkpkg(root, name, approve=True, mutate=None, extra_files=None,
          manifest_bad=False):
    d = os.path.join(root, name); os.makedirs(d)
    m = dict(BASE); m["id"] = name
    if mutate: mutate(m)
    with open(os.path.join(d, "package.json"), "w", newline="\n") as f:
        json.dump(m, f)
    with open(os.path.join(d, "task.txt"), "w") as f:
        f.write("task\n" + ("APPROVED: ROBERT\n" if approve else ""))
    for fn, data in (extra_files or {}).items():
        with open(os.path.join(d, fn), "wb") as f: f.write(data)
    if manifest_bad:
        data = b"payload-bytes"
        with open(os.path.join(d, "data.bin"), "wb") as f: f.write(data)
        entries = [{"name": "data.bin", "bytes": len(data),
                    "sha256": hashlib.sha256(b"different").hexdigest()}]
        with open(os.path.join(d, "manifest.json"), "w", newline="\n") as f:
            json.dump(entries, f)
    return d

SUBSET_DIR = None

def run_gov(pkg, shadow=False):
    cmd = [sys.executable, RUN, "--checks", SUBSET_DIR or CHECKS,
           "--package", pkg]
    if shadow: cmd.append("--shadow")
    env = dict(os.environ)
    v = find_validator()
    if v and "VALIDATOR_PATH" not in env:
        env["VALIDATOR_PATH"] = v
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    verdicts = {}
    for line in r.stdout.splitlines():
        parts = line.split(" ", 3)
        if len(parts) >= 3 and parts[0] == "CHECK":
            verdicts[parts[1]] = parts[2] == "PASS"
    return r.returncode, verdicts

def main():
    global SUBSET_DIR
    root = tempfile.mkdtemp(prefix="governor-battery-")
    SUBSET_DIR = build_subset(root)
    print("SCOPE: subset of 5 checks (" +
          ", ".join(SUBSET) + "); excluded by name: " +
          ", ".join(EXCLUDED))
    cases = []
    cases.append(("GOOD", mkpkg(root, "GOOD-001"), dict(ALLPASS), 0))
    exp = dict(ALLPASS); exp["check_approval"] = False
    cases.append(("NOAPPROVE", mkpkg(root, "NOAP-001", approve=False), exp, 1))
    exp = dict(ALLPASS); exp["check_envelope"] = False
    cases.append(("BADENV", mkpkg(root, "BENV-001", mutate=lambda m: m.pop("risk")), exp, 1))
    exp = dict(ALLPASS); exp["check_paths"] = False
    cases.append(("STRAY", mkpkg(root, "STRY-001",
                  mutate=lambda m: m.update(payload={"paths": ["task.txt"]}),
                  extra_files={"stray.bin": b"x"}), exp, 1))
    exp = dict(ALLPASS); exp["check_pins"] = False
    cases.append(("BADPIN", mkpkg(root, "BPIN-001", manifest_bad=True), exp, 1))
    checks = []
    for label, pkg, expected, want_rc in cases:
        rc, verdicts = run_gov(pkg)
        ok = rc == want_rc and verdicts == expected
        checks.append((f"{label}: verdicts+rc match", ok))
    rc, _v = run_gov(cases[1][1], shadow=True)
    checks.append(("shadow mode never gates (rc 0 on a failing package)", rc == 0))
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks: print(("PASS " if ok else "FAIL ") + n)
    print(f"BATTERY: {len(checks) - len(bad)}/{len(checks)}")
    shutil.rmtree(root, ignore_errors=True)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
