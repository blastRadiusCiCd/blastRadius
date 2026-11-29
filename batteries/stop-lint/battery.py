#!/usr/bin/env python3
"""Battery for stop_lint.py: synthetic fixtures, no network, no live
record files (evidence pointers aim at this file itself, which exists,
or at a named missing file). Run: python3 battery.py"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "stop_lint.py")
SELF = os.path.join(HERE, "battery.py")

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def run(text):
    fd, path = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w") as fh:
        fh.write(text)
    r = subprocess.run([sys.executable, TOOL, path],
                       capture_output=True, text=True)
    os.unlink(path)
    return r.stdout


VALID = (f"ITEM alpha | BLOCKER corpus missing | CLASS G5 | "
         f"TRIED read the record this session | UNBLOCKS named party "
         f"delivers the corpus | POOLED-BY phoenix | TIME 2026-11-28 "
         f"14:00 CST | EVIDENCE {SELF}\n")
out = run(VALID)
check("valid full entry is clean", "LINT: 0 violation" in out)

FIVE = (f"STREAM phone | ITEM beta | CLASS G5 | TRIED record read, "
        f"see {SELF} | UNBLOCKS named party acts\n")
out = run(FIVE)
check("section-5 one-line form is clean", "LINT: 0 violation" in out)

out = run("ITEM alpha | CLASS G5 | TRIED x\n")
check("missing fields flagged", "MISSING-FIELDS" in out)

out = run(VALID.replace("CLASS G5", "CLASS G9"))
check("bad class flagged", "BAD-CLASS" in out)

out = run(VALID.replace(SELF, "/no/such/evidence-file.md"))
check("unopenable evidence flagged", "EVIDENCE-NOT-OPENABLE" in out)

out = run(VALID.replace(f" | EVIDENCE {SELF}", ""))
check("missing evidence flagged", "NO-EVIDENCE-POINTER" in out)

out = run(VALID.replace("CLASS G5", "CLASS G6").replace(
    SELF, "/no/such/evidence-file.md"))
check("G6 without evidence flagged for re-test", "G6-RETEST" in out)

out = run("STOP DECLARED by the phone stream - nothing can proceed\n")
check("per-stream STOP flagged", "PER-STREAM-OR-MALFORMED-STOP" in out)

AGG = ("STOP DECLARED 2026-11-28 14:00 CST - aggregate sweep of 3 "
       "streams, all parked; declaration per section 1.\n")
out = run(AGG)
check("aggregate STOP form is clean", "LINT: 0 violation" in out)

out = run(VALID.rstrip("\n") + " | NOTE ping the owner now\n")
check("ping-shaped entry flagged", "PING-SHAPED" in out)

out = run(VALID.replace("UNBLOCKS named party delivers the corpus",
                        "UNBLOCKS another stream decides"))
check("circular unblock flagged", "CIRCULAR-UNBLOCK" in out)

out = run("# Pool Queue Log\nan ordinary narrative line, no entry\n")
check("narrative lines ignored", "LINT: 0 violation" in out)

total = 12
print(f"BATTERY: {total - len(fails)}/{total}")
sys.exit(1 if fails else 0)
