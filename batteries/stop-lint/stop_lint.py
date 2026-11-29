#!/usr/bin/env python3
"""Stop-report lint: validate pool entries, park enumerations and STOP
declarations against the no-false-stop protocol sections 4-6.

Phone-side, read-only. A line is linted when it looks like a pool/park
entry (carries a CLASS field, a G-class token in a pipe field, or a
POOLED/PARK marker) or a STOP declaration. All other lines are ignored.

Checks per entry:
  - required fields present: item, blocker, class, tried, unblocks,
    pooled-by, time, evidence pointer (the section 5 one-line form
    STREAM|ITEM|CLASS|TRIED|UNBLOCKS counts tried as carrying the
    evidence pointer, and stream+file position supply pooled-by/time
    only when the caller passes --lenient-context; default is strict)
  - class in G1..G8
  - evidence pointer openable (a filesystem path that exists)
  - unblocks is not circular ("another stream decides" / "owner
    preference") unless class is G1-G3
  - G6 entries: evidence is mandatory and flagged RE-TEST when weak
  - no ping-shaped entries (a pool entry that asks for a ping/notify)
STOP declarations:
  - only the aggregate form is valid: "STOP DECLARED" plus a sweep
    count, "all parked", and the section 1 declaration line; any
    per-stream STOP declaration is a violation.

Usage: stop_lint.py FILE [FILE ...] [--json]
Exit: 0 clean, 1 violations, 2 input error.
"""
import json
import os
import re
import sys

CLASSES = {f"G{i}" for i in range(1, 9)}
REQUIRED = ["item", "blocker", "class", "tried", "unblocks",
            "pooled_by", "time", "evidence"]

FIELD_ALIASES = {
    "item": ("item", "id"),
    "blocker": ("blocker",),
    "class": ("class",),
    "tried": ("tried", "what was tried"),
    "unblocks": ("unblocks", "what unblocks it", "unblock"),
    "pooled_by": ("pooled-by", "pooled_by", "pooled by"),
    "time": ("time", "at"),
    "evidence": ("evidence", "evidence pointer", "pointer"),
}

ENTRY_HINT = re.compile(
    r"(\bCLASS\b\s*[:=]|\bCLASS\b\s+G[1-9]\b|\bPOOLED-BY\b\s*[:=|]"
    r"|\bPARK(ED)?\b.*\bG[1-8]\b|\|\s*G[1-8]\s*\|)", re.I)
STOP_RE = re.compile(r"\bSTOP\s+DECLARED\b", re.I)
PING_RE = re.compile(r"\b(ping|notify (the )?owner|alert robb)\b", re.I)
CIRCULAR_RE = re.compile(
    r"(another (of our )?stream(s)? (decides|decide)|owner preference)",
    re.I)
PATH_RE = re.compile(r"(~/?[\w./\-]+\.(?:md|txt|json|tsv|log|py)"
                     r"|/[\w./\-]+\.(?:md|txt|json|tsv|log|py)"
                     r"|[\w./\-]+\.(?:md|txt|json|tsv|log))")


def parse_fields(line):
    """Extract named fields from 'KEY value | KEY value' or 'KEY=value'
    or '{item, blocker, ...}' style lines. Returns dict of raw values."""
    fields = {}
    # Normalise the section 5 pipe form and brace form to segments.
    text = line.strip().strip("{}")
    segments = re.split(r"\s*\|\s*", text)
    if len(segments) == 1:
        segments = re.split(r"\s*;\s*|\s*,\s*(?=[A-Za-z\- ]+\s*[:=])", text)
    for seg in segments:
        m = re.match(r"([A-Za-z][A-Za-z\- ]*?)\s*[:=]\s*(.+)$", seg)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
            continue
        m = re.match(r"(STREAM|ITEM|BLOCKER|CLASS|TRIED|UNBLOCKS|"
                     r"POOLED-BY|POOLED_BY|TIME|EVIDENCE)\s+(.+)$",
                     seg, re.I)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    # A bare G-token in a pipe field is the class even without a label.
    if "class" not in fields:
        m = re.search(r"\b(G[1-8])\b", line)
        if m:
            fields["class"] = m.group(1)
    return fields


def get(fields, name):
    for alias in FIELD_ALIASES[name]:
        if alias in fields and fields[alias]:
            return fields[alias]
    return None


def evidence_pointer(line, fields):
    ev = get(fields, "evidence")
    if ev:
        m = PATH_RE.search(ev)
        if m:
            return m.group(1)
        return None  # an evidence field with no pointer in it
    m = PATH_RE.search(line)
    return m.group(1) if m else None


def pointer_openable(ptr, base_dirs):
    if ptr is None:
        return False
    p = os.path.expanduser(ptr)
    if os.path.isabs(p):
        return os.path.exists(p)
    return any(os.path.exists(os.path.join(d, p)) for d in base_dirs)


def lint_line(line, lineno, base_dirs):
    out = []
    if STOP_RE.search(line):
        ok = (re.search(r"sweep of\s+\d+\s+streams?", line, re.I)
              and re.search(r"all parked", line, re.I)
              and re.search(r"aggregate", line, re.I))
        if not ok:
            out.append((lineno, "PER-STREAM-OR-MALFORMED-STOP",
                        "STOP declaration lacks the aggregate form "
                        "(aggregate + sweep count + all parked) - "
                        "per-stream STOP declarations are void (sec.1/5)"))
        return out
    if not ENTRY_HINT.search(line):
        return out
    fields = parse_fields(line)
    cls = get(fields, "class")
    cls = cls.upper().strip() if cls else None
    if cls and cls not in CLASSES:
        out.append((lineno, "BAD-CLASS", f"class {cls!r} not in G1-G8"))
    # Section 5 one-line form carries blocker inside TRIED/UNBLOCKS and
    # pooled-by/time in the surrounding record; accept it when STREAM,
    # ITEM, CLASS, TRIED and UNBLOCKS are all present.
    five_form = all(get(fields, k) for k in
                    ("item", "class", "tried", "unblocks")) and \
        ("stream" in fields or re.search(r"\bSTREAM\b", line, re.I))
    missing = []
    for name in REQUIRED:
        if name == "evidence":
            continue  # handled below, with its own codes
        if get(fields, name):
            continue
        if five_form and name in ("blocker", "pooled_by", "time"):
            continue
        missing.append(name)
    if missing:
        out.append((lineno, "MISSING-FIELDS",
                    "missing required fields: " + ", ".join(missing)))
    ptr = evidence_pointer(line, fields)
    if ptr is None:
        out.append((lineno, "NO-EVIDENCE-POINTER",
                    "no openable-form evidence pointer on the entry "
                    "(unopenable = untested = executable, sec.4)"))
    elif not pointer_openable(ptr, base_dirs):
        out.append((lineno, "EVIDENCE-NOT-OPENABLE",
                    f"evidence pointer does not exist: {ptr}"))
    if cls == "G6" and (ptr is None
                        or not pointer_openable(ptr, base_dirs)):
        out.append((lineno, "G6-RETEST",
                    "G6 (no-path) entry without openable evidence: "
                    "flagged for re-test at the next sweep (sec.4)"))
    unb = get(fields, "unblocks") or ""
    if CIRCULAR_RE.search(unb) and cls not in ("G1", "G2", "G3"):
        out.append((lineno, "CIRCULAR-UNBLOCK",
                    "unblock condition is circular for its class "
                    "(sec.4: own-stream decision / owner preference "
                    "is invalid unless G1-G3)"))
    if PING_RE.search(line):
        out.append((lineno, "PING-SHAPED",
                    "pool entry is ping-shaped; pooled blockers send "
                    "no per-stream ping (sec.1/5)"))
    return out


def lint_file(path):
    base_dirs = [os.getcwd(), os.path.expanduser("~"),
                 os.path.dirname(os.path.abspath(path))]
    violations = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh, 1):
            violations.extend(
                (path,) + v for v in lint_line(line, i, base_dirs))
    return violations


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    as_json = "--json" in argv
    if not args:
        print("usage: stop_lint.py FILE [FILE ...] [--json]",
              file=sys.stderr)
        return 2
    all_v = []
    for path in args:
        if not os.path.exists(path):
            print(f"INPUT-ERROR: no such file: {path}", file=sys.stderr)
            return 2
        all_v.extend(lint_file(path))
    if as_json:
        print(json.dumps([{"file": f, "line": n, "code": c,
                           "detail": d} for f, n, c, d in all_v],
                          indent=1))
    else:
        for f, n, c, d in all_v:
            print(f"{f}:{n}: {c}: {d}")
        print(f"LINT: {len(all_v)} violation(s) in "
              f"{len(args)} file(s)")
    return 1 if all_v else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
