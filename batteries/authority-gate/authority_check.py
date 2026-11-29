#!/usr/bin/env python3
"""Verifiable-authority checker: the filing-path gate.

A package is authority-valid only if all of the following hold:

- it carries a PACKAGE_ID line exactly equal to its filename stem
  (ARCH-000107-PACKAGE.txt -> ARCH-000107);
- it carries an ACTION_CLASS line whose token is in the class vocabulary
  held by the standing-rule registry;
- it carries at least one OUTSIDE_EVIDENCE line, and every such line cites
  a store-issued reference (OW, SR, or CR) that resolves in its own store
  and covers the declared ACTION_CLASS.

In-body approval claims (an "APPROVED:" line or any prose claim of
approval) are ignored: they are not evidence. This tool only verifies; it
never issues evidence and never prompts anyone. Missing evidence is a
reject, not a wait.

Usage:
    authority_check.py check <package-file> [--store <dir>]
                           [--now <iso-ts>] [--log-dir <dir>] [--no-log]

Exit 0 = PASS. Exit 1 = REJECT (one line per defect, each carrying its
reject code). Exit 2 = operational error (unreadable package or store).
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import authority_store as store

# Reject codes (fixed vocabulary; do not invent new ones).
NO_OUTSIDE_EVIDENCE = "NO_OUTSIDE_EVIDENCE"
MALFORMED_REF = "MALFORMED_REF"
ID_MISMATCH = "ID_MISMATCH"
UNRESOLVED_REF = "UNRESOLVED_REF"
STALE_RULE = "STALE_RULE"
CLASS_MISMATCH = "CLASS_MISMATCH"
SCOPE_MISMATCH = "SCOPE_MISMATCH"

PACKAGE_ID_RE = re.compile(r"^ARCH-\d{6}$")
CLASS_TOKEN_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
OW_ID_RE = re.compile(r"^OW-\d{8}T\d{6}Z-\d+$")
SR_ID_RE = re.compile(r"^SR-([A-Za-z0-9][A-Za-z0-9_-]*)@(\d+)$")
CR_ID_RE = re.compile(r"^CR-\S+$")
ID_RES = {"OW": OW_ID_RE, "SR": SR_ID_RE, "CR": CR_ID_RE}
EVIDENCE_TYPES = ("OW", "SR", "CR")


def filename_stem(path):
    """ARCH-000107-PACKAGE.txt -> ARCH-000107 (extension and the -PACKAGE
    suffix are not part of the id)."""
    base = os.path.basename(path)
    stem, _ext = os.path.splitext(base)
    if stem.endswith("-PACKAGE"):
        stem = stem[: -len("-PACKAGE")]
    return stem


def parse_package(text):
    """Collect the authority fields. Approval lines are never collected."""
    package_ids, action_classes, evidence_values = [], [], []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("PACKAGE_ID:"):
            package_ids.append(line.split(":", 1)[1].strip())
        elif line.startswith("ACTION_CLASS:"):
            action_classes.append(line.split(":", 1)[1].strip())
        elif line.startswith("OUTSIDE_EVIDENCE:"):
            evidence_values.append(line.split(":", 1)[1].strip())
    return package_ids, action_classes, evidence_values


def _in_window(now, start, end):
    if start is not None and now < start:
        return False
    if end is not None and now >= end:
        return False
    return True


def resolve_ow(ref_id, package_id, action_class, ledger, now, defects):
    row = store.find_ledger_row(ledger, ref_id)
    if row is None or row.get("type") != "OW" or not store.verify_row_hash(row):
        defects.append((UNRESOLVED_REF,
                        "%s not found in the owner-word store" % ref_id))
        return
    if row.get("revoked"):
        defects.append((STALE_RULE, "%s has been revoked" % ref_id))
        return
    valid_from = store.parse_ts(row.get("valid_from"))
    valid_to = store.parse_ts(row.get("valid_to"))
    if not _in_window(now, valid_from, valid_to):
        defects.append((STALE_RULE,
                        "%s is outside its validity window" % ref_id))
        return
    kind = row.get("scope_kind")
    value = row.get("scope_value")
    if kind == "package_id":
        if package_id is not None and value != package_id:
            defects.append((SCOPE_MISMATCH,
                            "%s names package %s, not %s"
                            % (ref_id, value, package_id)))
    elif kind == "action_class":
        if action_class is not None and value != action_class:
            defects.append((SCOPE_MISMATCH,
                            "%s names class %s, not %s"
                            % (ref_id, value, action_class)))
    else:
        defects.append((SCOPE_MISMATCH,
                        "%s carries an unknown scope kind %r" % (ref_id, kind)))


def resolve_sr(ref_id, match, action_class, registry, now, defects):
    ruleid = match.group(1)
    rev = int(match.group(2))
    row = store.find_rule(registry, ruleid, rev)
    if row is None:
        defects.append((UNRESOLVED_REF,
                        "%s not found in the standing-rule registry" % ref_id))
        return
    if not store.verify_row_hash(row):
        defects.append((UNRESOLVED_REF,
                        "%s failed its store content-hash check" % ref_id))
        return
    current = store.current_rule(registry, ruleid)
    if row.get("status") != "active" or current is None \
            or current.get("rev") != rev:
        defects.append((STALE_RULE,
                        "%s is not the current active rev of rule %s"
                        % (ref_id, ruleid)))
        return
    eff_from = store.parse_ts(row.get("effective_from"))
    eff_to = store.parse_ts(row.get("effective_to"))
    if not _in_window(now, eff_from, eff_to):
        defects.append((STALE_RULE,
                        "%s is outside its effective window" % ref_id))
        return
    if action_class is not None \
            and action_class not in row.get("classes", []):
        defects.append((CLASS_MISMATCH,
                        "%s does not authorize class %s"
                        % (ref_id, action_class)))


def resolve_cr(ref_id, action_class, ledger, defects):
    row = store.find_ledger_row(ledger, ref_id)
    if row is None or row.get("type") != "CR" or not store.verify_row_hash(row):
        defects.append((UNRESOLVED_REF,
                        "%s not found in the continuation store" % ref_id))
        return
    if row.get("revoked"):
        defects.append((UNRESOLVED_REF, "%s has been revoked" % ref_id))
        return
    if not row.get("closed_authorized"):
        defects.append((UNRESOLVED_REF,
                        "%s does not close an authorized prior run" % ref_id))
        return
    if action_class is not None \
            and action_class not in row.get("authorized_classes", []):
        defects.append((SCOPE_MISMATCH,
                        "%s does not carry class %s forward"
                        % (ref_id, action_class)))


def check_package(pkg_path, store_dir, now):
    """Returns (package_id, action_class, evidence_refs, defects)."""
    defects = []
    with open(pkg_path, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    registry = store.load_registry(store_dir)
    ledger = store.load_ledger(store_dir)
    vocabulary = registry.get("classes", [])

    package_ids, action_classes, evidence_values = parse_package(text)

    package_id = None
    if not package_ids:
        defects.append((MALFORMED_REF, "missing PACKAGE_ID line"))
    elif len(set(package_ids)) > 1:
        defects.append((MALFORMED_REF, "conflicting PACKAGE_ID lines"))
    else:
        package_id = package_ids[0]
        if not PACKAGE_ID_RE.match(package_id):
            defects.append((MALFORMED_REF,
                            "PACKAGE_ID %r is not of the form ARCH-NNNNNN"
                            % package_id))
            package_id = None
    if package_id is not None:
        stem = filename_stem(pkg_path)
        if package_id != stem:
            defects.append((ID_MISMATCH,
                            "PACKAGE_ID %s != filename stem %s"
                            % (package_id, stem)))

    action_class = None
    if not action_classes:
        defects.append((MALFORMED_REF, "missing ACTION_CLASS line"))
    elif len(set(action_classes)) > 1:
        defects.append((MALFORMED_REF, "conflicting ACTION_CLASS lines"))
    else:
        action_class = action_classes[0]
        if not CLASS_TOKEN_RE.match(action_class):
            defects.append((MALFORMED_REF,
                            "ACTION_CLASS %r is not a single token"
                            % action_class))
            action_class = None
        elif action_class not in vocabulary:
            defects.append((CLASS_MISMATCH,
                            "ACTION_CLASS %s is not in the registry class "
                            "vocabulary" % action_class))

    evidence_refs = []
    if not evidence_values:
        defects.append((NO_OUTSIDE_EVIDENCE,
                        "no OUTSIDE_EVIDENCE line; in-body approval claims "
                        "do not count"))
    for value in evidence_values:
        parts = value.split()
        if len(parts) != 2 or parts[0] not in EVIDENCE_TYPES:
            defects.append((MALFORMED_REF,
                            "OUTSIDE_EVIDENCE line %r is not '<type> <id>'"
                            % value))
            continue
        ref_type, ref_id = parts
        evidence_refs.append("%s %s" % (ref_type, ref_id))
        match = ID_RES[ref_type].match(ref_id)
        if not match:
            defects.append((MALFORMED_REF,
                            "%s id %r is malformed" % (ref_type, ref_id)))
            continue
        if ref_type == "OW":
            resolve_ow(ref_id, package_id, action_class, ledger, now, defects)
        elif ref_type == "SR":
            resolve_sr(ref_id, match, action_class, registry, now, defects)
        else:
            resolve_cr(ref_id, action_class, ledger, defects)

    # Dedupe identical defects, keep first-seen order.
    seen = set()
    unique = []
    for defect in defects:
        if defect not in seen:
            seen.add(defect)
            unique.append(defect)
    return package_id, action_class, evidence_refs, unique


def write_log(log_dir, record, accepted):
    os.makedirs(log_dir, exist_ok=True)
    name = "filing-accept-log.jsonl" if accepted else "filing-reject-log.jsonl"
    with open(os.path.join(log_dir, name), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(prog="authority_check.py",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check one package file")
    p_check.add_argument("package_file")
    p_check.add_argument("--store", default=os.path.join(here, "store"),
                         help="store directory (default: ./store)")
    p_check.add_argument("--now", default=None,
                         help="evaluation time, ISO-8601 (default: now, UTC)")
    p_check.add_argument("--log-dir", default=os.path.join(here, "logs"),
                         help="filing log directory (default: ./logs)")
    p_check.add_argument("--no-log", action="store_true",
                         help="do not append to the filing logs")
    args = parser.parse_args(argv)

    if args.now:
        try:
            now = store.parse_ts(args.now)
        except ValueError:
            print("ERROR unparseable --now value %r" % args.now,
                  file=sys.stderr)
            return 2
    else:
        now = datetime.now(timezone.utc)

    try:
        package_id, action_class, evidence_refs, defects = check_package(
            args.package_file, args.store, now)
    except (OSError, ValueError) as exc:
        print("ERROR %s" % exc, file=sys.stderr)
        return 2

    run_id = store.gen_ulid()
    try:
        registry = store.load_registry(args.store)
        ledger = store.load_ledger(args.store)
        store_revisions = {
            "sr_current_revs": {
                r["ruleid"]: r["rev"]
                for r in [store.current_rule(registry, rid)
                          for rid in {row.get("ruleid")
                                      for row in registry.get("rules", [])}]
                if r is not None
            },
            "ledger_rows": len(ledger),
        }
    except (OSError, ValueError):
        store_revisions = {}

    accepted = not defects
    record = {
        "ts": store.fmt_ts(now),
        "checker_run": run_id,
        "package_id": package_id or "UNKNOWN",
        "action_class": action_class or "UNKNOWN",
        "status": "ACCEPT" if accepted else "REJECT",
        "reason_code": None if accepted else defects[0][0],
        "reason_codes": [code for code, _detail in defects],
        "evidence_refs": evidence_refs,
        "store_revisions": store_revisions,
    }
    if not args.no_log:
        write_log(args.log_dir, record, accepted)

    if accepted:
        print("PASS %s class=%s evidence=%s"
              % (package_id, action_class, "; ".join(evidence_refs)))
        return 0
    for code, detail in defects:
        print("REJECT %s %s" % (code, detail))
    return 1


if __name__ == "__main__":
    sys.exit(main())
