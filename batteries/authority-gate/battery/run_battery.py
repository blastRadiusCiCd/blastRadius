#!/usr/bin/env python3
"""Battery for the authority gate.

Builds a throwaway store with authority_mint.py (deterministic timestamps,
so the issued ids are known constants), then runs authority_check.py over
every fixture package in ./fixtures at a fixed evaluation time and asserts
the exit code and the exact set of reject codes. Also asserts the filing
logs were written. Exits 0 only if every case passes.
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
CHECK = os.path.join(TOOL, "authority_check.py")
MINT = os.path.join(TOOL, "authority_mint.py")
FIXTURES = os.path.join(HERE, "fixtures")
NOW = "2026-11-28T12:30:00Z"

# fixture filename -> (expect_pass, expected reject-code set)
CASES = {
    # valid owner-word evidence, scoped to the declared class
    "ARCH-000201-PACKAGE.txt": (True, set()),
    # valid standing-rule evidence at the current rev
    "ARCH-000202-PACKAGE.txt": (True, set()),
    # valid continuation-record evidence
    "ARCH-000203-PACKAGE.txt": (True, set()),
    # in-body APPROVED only, no evidence line at all
    "ARCH-000204-PACKAGE.txt": (False, {"NO_OUTSIDE_EVIDENCE"}),
    # PACKAGE_ID does not equal the filename stem
    "ARCH-000205-PACKAGE.txt": (False, {"ID_MISMATCH"}),
    # malformed evidence id
    "ARCH-000206-PACKAGE.txt": (False, {"MALFORMED_REF"}),
    # well-formed owner-word id that was never issued
    "ARCH-000207-PACKAGE.txt": (False, {"UNRESOLVED_REF"}),
    # standing rule cited at a superseded rev
    "ARCH-000208-PACKAGE.txt": (False, {"STALE_RULE"}),
    # rule covers QUEUE_STATUS; package declares EXECUTE
    "ARCH-000209-PACKAGE.txt": (False, {"CLASS_MISMATCH"}),
    # one good line + one forged line: the forged line fails the package
    "ARCH-000210-PACKAGE.txt": (False, {"UNRESOLVED_REF"}),
    # class token outside the registry vocabulary fails closed
    "ARCH-000211-PACKAGE.txt": (False, {"CLASS_MISMATCH"}),
    # owner word names a different package
    "ARCH-000212-PACKAGE.txt": (False, {"SCOPE_MISMATCH"}),
    # owner word names this package exactly
    "ARCH-000213-PACKAGE.txt": (True, set()),
    # missing PACKAGE_ID line
    "ARCH-000214-PACKAGE.txt": (False, {"MALFORMED_REF"}),
}

EXPECTED_MINTS = [
    "SR-queue@1",
    "SR-queue@2",
    "OW-20261128T120000Z-0001",
    "OW-20261128T120500Z-0001",
    "CR-RUN-0001",
]


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def mint(store_dir, *argv):
    rc, out, err = run([sys.executable, MINT, "--store", store_dir] +
                       list(argv))
    if rc != 0:
        raise SystemExit("mint failed: %s\n%s" % (" ".join(argv), err))
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="authority-gate-battery-")
    store_dir = os.path.join(tmp, "store")
    log_dir = os.path.join(tmp, "logs")

    issued = []
    mint(store_dir, "init")
    issued.append(mint(store_dir, "add-rule", "--ruleid", "queue",
                       "--classes", "QUEUE_STATUS",
                       "--effective-from", "2026-01-01T00:00:00Z"))
    issued.append(mint(store_dir, "revise-rule", "--ruleid", "queue",
                       "--effective-from", "2026-01-01T00:00:00Z"))
    issued.append(mint(store_dir, "mint-ow",
                       "--scope-kind", "action_class",
                       "--scope-value", "QUEUE_STATUS",
                       "--at", "2026-11-28T12:00:00Z"))
    issued.append(mint(store_dir, "mint-ow",
                       "--scope-kind", "package_id",
                       "--scope-value", "ARCH-000213",
                       "--at", "2026-11-28T12:05:00Z"))
    issued.append(mint(store_dir, "mint-cr",
                       "--run-id", "RUN-0001",
                       "--prior-run-id", "RUN-0000",
                       "--classes", "QUEUE_STATUS",
                       "--at", "2026-11-28T12:10:00Z"))
    setup_ok = issued == EXPECTED_MINTS
    print("store setup: %s (issued: %s)"
          % ("OK" if setup_ok else "MISMATCH", ", ".join(issued)))
    if not setup_ok:
        print("  expected: %s" % ", ".join(EXPECTED_MINTS))

    passed = failed = 0
    failures = []
    for name in sorted(CASES):
        expect_pass, expect_codes = CASES[name]
        rc, out, err = run([sys.executable, CHECK, "check",
                            os.path.join(FIXTURES, name),
                            "--store", store_dir,
                            "--now", NOW,
                            "--log-dir", log_dir])
        got_codes = set()
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] == "REJECT":
                got_codes.add(parts[1])
        ok = (rc == 0) == expect_pass and got_codes == expect_codes
        if ok:
            passed += 1
            print("PASS  %s" % name)
        else:
            failed += 1
            failures.append(name)
            print("FAIL  %s  exit=%d codes=%s (expected pass=%s codes=%s)"
                  % (name, rc, sorted(got_codes), expect_pass,
                     sorted(expect_codes)))
            if out:
                print("      checker: %s" % out.replace("\n", " | "))
            if err:
                print("      stderr: %s" % err)

    # Filing logs: every check appends exactly one row to exactly one log.
    log_ok = True
    counts = {}
    for fname in ("filing-accept-log.jsonl", "filing-reject-log.jsonl"):
        path = os.path.join(log_dir, fname)
        rows = []
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                rows = [json.loads(line) for line in fh if line.strip()]
        counts[fname] = len(rows)
    expect_accepts = sum(1 for v in CASES.values() if v[0])
    expect_rejects = len(CASES) - expect_accepts
    if counts.get("filing-accept-log.jsonl") != expect_accepts \
            or counts.get("filing-reject-log.jsonl") != expect_rejects:
        log_ok = False
    print("filing logs: %s (accept rows=%s expected %d, reject rows=%s "
          "expected %d)"
          % ("OK" if log_ok else "MISMATCH",
             counts.get("filing-accept-log.jsonl"), expect_accepts,
             counts.get("filing-reject-log.jsonl"), expect_rejects))

    total_ok = setup_ok and log_ok and failed == 0
    print("battery: %d/%d cases passed%s"
          % (passed, len(CASES),
             "" if total_ok else " -- FAILURES PRESENT"))
    return 0 if total_ok else 1


if __name__ == "__main__":
    sys.exit(main())
