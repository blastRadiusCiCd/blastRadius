#!/usr/bin/env python3
"""Battery for the Motion Ledger (B1 acceptance).

Proves, on temp copies wherever the test is destructive:
  - seeding appends exactly one new row
  - the written row carries the sole writer id
  - a second distinct writer id is rejected, row count unchanged
  - an invalid kind is rejected, row count unchanged
  - an invalid sha256 is rejected, row count unchanged
  - torn-line detection: motion_status and ledger_append both fail
    loud on a temp copy with a torn last line, and write nothing
  - the real ledger's seed row (PEN-DRAIN-1-B1) is present, carries
    the sole writer id, and pins the sha256 of the source record

Prints PASS/FAIL per check and a final count. Exit 0 iff all pass.
"""
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APPEND = os.path.join(HERE, "ledger_append.py")
STATUS = os.path.join(HERE, "motion_status.py")
REAL_LEDGER = os.path.expanduser(
    "~/workspace/agent-system-notes/spine/motion-ledger.tsv"
)
SOURCE = os.path.expanduser(
    "~/workspace/agent-system-notes/imperatives/grok-reply-acceleration.txt"
)
SOLE_WRITER = "spine-ledger"
SEED_ITEM = "PEN-DRAIN-1-B1"
RESPONSE_ID = "59d9a36e-a8f0-4f7b-a775-1e4b00ac04cf"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" -- {detail}" if detail else ""))


def run(script, *args):
    return subprocess.run(
        [sys.executable, script, *args], capture_output=True, text=True
    )


def append(ledger, writer, kind, item, sha, note):
    return run(
        APPEND, "--ledger", ledger, "--writer-id", writer, "--kind", kind,
        "--item-id", item, "--sha256", sha, "--note", note,
    )


def row_count(ledger):
    if not os.path.exists(ledger):
        return 0
    with open(ledger, encoding="utf-8") as fh:
        return len([ln for ln in fh.read().splitlines() if ln])


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def main():
    source_sha = sha256_of(SOURCE)
    note = f"B1 seed dispatch; source record response id {RESPONSE_ID}"

    with tempfile.TemporaryDirectory() as tmp:
        led = os.path.join(tmp, "motion-ledger.tsv")

        before = row_count(led)
        r = append(led, SOLE_WRITER, "TOOL_COMMITTED", SEED_ITEM, source_sha, note)
        after = row_count(led)
        check("seed append succeeds", r.returncode == 0, r.stderr.strip())
        check("exactly one new row from seeding", before == 0 and after == 1,
              f"before={before} after={after}")

        with open(led, encoding="utf-8") as fh:
            fields = fh.read().splitlines()[0].split("\t")
        check("row has 6 columns", len(fields) == 6, f"cols={len(fields)}")
        check("writer id match", len(fields) > 1 and fields[1] == SOLE_WRITER,
              f"writer={fields[1] if len(fields) > 1 else 'NONE'}")
        check("seed row kind/item/sha",
              fields[2:5] == ["TOOL_COMMITTED", SEED_ITEM, source_sha])

        r = append(led, "intruder", "TOOL_COMMITTED", "X-1", source_sha, "intruder try")
        check("second writer rejected", r.returncode != 0, f"rc={r.returncode}")
        check("row count unchanged after second writer", row_count(led) == 1)

        r = append(led, SOLE_WRITER, "BOGUS_KIND", "X-2", source_sha, "bad kind")
        check("invalid kind rejected", r.returncode != 0, f"rc={r.returncode}")
        check("row count unchanged after invalid kind", row_count(led) == 1)

        r = append(led, SOLE_WRITER, "TOOL_COMMITTED", "X-3", "not-a-sha", "bad sha")
        check("invalid sha256 rejected", r.returncode != 0, f"rc={r.returncode}")
        check("row count unchanged after invalid sha256", row_count(led) == 1)

        r = run(STATUS, "--ledger", led)
        check("motion_status ok on good ledger", r.returncode == 0)

        torn = os.path.join(tmp, "torn.tsv")
        with open(led, encoding="utf-8") as fh:
            good = fh.read()
        with open(torn, "w", encoding="utf-8") as fh:
            fh.write(good + "2026-11-28T16:00:00-06:00\tspine-ledger\tTOOL_COMMIT")
        r = run(STATUS, "--ledger", torn)
        check("torn-line detection in motion_status", r.returncode != 0,
              f"rc={r.returncode}")
        torn_before = row_count(torn)
        r = append(torn, SOLE_WRITER, "TOOL_COMMITTED", "X-4", source_sha, "on torn")
        check("append on torn ledger rejected", r.returncode != 0, f"rc={r.returncode}")
        with open(torn, encoding="utf-8") as fh:
            torn_lines = fh.read()
        check("torn ledger unchanged by rejected append",
              torn_lines == good + "2026-11-28T16:00:00-06:00\tspine-ledger\tTOOL_COMMIT")

    # Real ledger seed row
    check("real ledger exists", os.path.exists(REAL_LEDGER))
    if os.path.exists(REAL_LEDGER):
        with open(REAL_LEDGER, encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln]
        seed = [ln.split("\t") for ln in lines if f"\t{SEED_ITEM}\t" in ln]
        check("real ledger seed row present exactly once", len(seed) == 1,
              f"found={len(seed)}")
        if seed:
            f = seed[0]
            check("real seed writer/kind/sha",
                  f[1] == SOLE_WRITER and f[2] == "TOOL_COMMITTED" and f[4] == source_sha)
            check("real seed note names response id", RESPONSE_ID in f[5])
        r = run(STATUS, "--ledger", REAL_LEDGER)
        check("motion_status ok on real ledger", r.returncode == 0)

    passed = sum(1 for _, ok in results if ok)
    print(f"BATTERY: PASS {passed} / FAIL {len(results) - passed} / TOTAL {len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
