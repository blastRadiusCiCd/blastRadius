#!/usr/bin/env python3
"""Pipeline-completeness gate (shipping side).

A package may not ship until this gate passes on its text.
It checks that the full pipeline is present on the page -
not just the build: prerequisites, evidence the artifact was
battered before the drop, pins the receiver verifies
against, install and verification steps, a return spec, and
boundaries. An unattended-action package must also state
its admission gate. A package that registers or re-registers
a Scheduled Task (or any recurring/autostart launcher) must
specify silent, windowless execution and state a no-window
verification (silent-launcher rule, owner directive
2026-11-28). Missing element = no ship.

Usage: pipeline_gate.py <package.txt> [more packages...]
Exit 0 = every package complete, 1 = any gap (named).

Bundle-bound prose (a GAP-LOG or similar log riding inside a
bundle) ships in sanitized form: pipeline_gate.py --sanitize
<log.md> [more logs...] runs the GAP-LOG sanitize transform
(sanitize_gap_log.py, beside this file) over each named file,
writes <file>.sanitized, and re-scans every result with the
fingerprint gate - a hit remaining after the transform fails
the run.
"""
import re, sys

COMMON = [
    ("header FROM: ROBERT", lambda t: "FROM: ROBERT" in t),
    ("approval line", lambda t: "APPROVED: ROBERT" in t),
    ("prerequisites stated", lambda t: "PREREQUISITE" in t),
    ("return spec", lambda t: "RETURN" in t),
    ("boundaries stated", lambda t: "BOUNDARIES" in t),
]
DROP_ONLY = [
    ("battery evidence (score n/n)",
     lambda t: re.search(r"BATTERY:?\s*\d+\s*/\s*\d+", t) is not None),
    ("pins named (sha256 or byte counts)",
     lambda t: "pin" in t.lower() and ("sha256" in t.lower()
                                       or "byte count" in t.lower())),
    ("install steps", lambda t: "INSTALL" in t),
    ("verification steps", lambda t: "VERIFY" in t),
]

def is_drop(t):
    return "BEGIN FILE" in t or "TOOL DROP" in t.upper()

def needs_admission(t):
    low = t.lower()
    return any(w in low for w in ("dispatcher", "unattended", "fires on"))

def registers_task(t):
    low = t.lower()
    return any(w in low for w in ("register-scheduledtask",
                                  "new-scheduledtaskaction",
                                  "schtasks /create",
                                  "scheduled task registration",
                                  "re-register"))

SILENT = [
    ("silent-execution marker (windowless launcher)",
     lambda t: any(m in t.lower() for m in ("pythonw",
                                            "windowstyle hidden",
                                            "windowless"))),
    ("no-window verification stated",
     lambda t: "no-window" in t.lower() or "no window" in t.lower()),
]

def check(path):
    with open(path, encoding="utf-8") as f:
        t = f.read()
    import os
    base = os.path.basename(path)
    if not (base.endswith("-PACKAGE.txt") or base.endswith(".arch.txt")):
        return ["staged name form (directives are *-PACKAGE.txt; "
                "bus envelopes are *.arch.txt)"]
    rules = list(COMMON)
    if is_drop(t):
        rules += DROP_ONLY
    if needs_admission(t):
        rules.append(("admission gate stated",
                      lambda t: "ADMISSION" in t))
    if registers_task(t):
        rules += SILENT
    gaps = [name for name, fn in rules if not fn(t)]
    return gaps

def sanitize_mode(paths):
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.path.insert(0, os.path.normpath(
        os.path.join(here, "..", "fingerprint-gate")))
    import sanitize_gap_log as S
    import fingerprint_scan as F
    precedent = F.load_precedent(F.default_precedent_path())
    cite_cache = {}
    bad = 0
    for path in paths:
        with open(path, encoding="utf-8") as f:
            result = S.sanitize(f.read())
        outpath = path + ".sanitized"
        with open(outpath, "w", encoding="utf-8") as f:
            f.write(result)
        hard = F.scan(outpath, precedent, cite_cache)["hard"]
        if hard:
            bad = 1
            print(f"FAIL {outpath}: {len(hard)} fingerprint hit(s) remain after sanitize")
            for n, why, text in hard:
                print(f"  L{n} [{why}] {text}")
        else:
            print(f"PASS {outpath}: sanitized, fingerprint-clean")
    return bad

def main():
    if sys.argv[1:2] == ["--sanitize"]:
        return sanitize_mode(sys.argv[2:])
    bad = 0
    for path in sys.argv[1:]:
        gaps = check(path)
        if gaps:
            bad = 1
            for g in gaps:
                print(f"FAIL {path}: missing {g}")
        else:
            print(f"PASS {path}: pipeline complete")
    return bad

if __name__ == "__main__":
    sys.exit(main())
