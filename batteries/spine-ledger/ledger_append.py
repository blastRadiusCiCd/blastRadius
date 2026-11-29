#!/usr/bin/env python3
"""Sole writer for the Motion Ledger.

Append-only. Every append is validated, flock-locked, and fsynced.
A second distinct writer id is rejected. A torn or invalid line in
the existing ledger fails loud (LEDGER TORN) and nothing is written.

Ledger columns (tab-separated, exactly 6):
  ts  writer_id  kind  item_id  sha256  note
"""
import argparse
import fcntl
import os
import re
import sys
from datetime import datetime

SOLE_WRITER = "spine-ledger"
KINDS = ("FILED_PACKAGE", "RESULT_ADMITTED", "TOOL_COMMITTED", "MOTION_ARTIFACT")
DEFAULT_LEDGER = os.path.expanduser(
    "~/workspace/agent-system-notes/spine/motion-ledger.tsv"
)
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


class LedgerTorn(Exception):
    pass


def validate_row(fields, lineno=None):
    where = f" line {lineno}" if lineno is not None else ""
    if len(fields) != 6:
        raise LedgerTorn(f"LEDGER TORN:{where} expected 6 columns, got {len(fields)}")
    ts, writer_id, kind, item_id, sha256, note = fields
    if not ts:
        raise LedgerTorn(f"LEDGER TORN:{where} empty ts")
    try:
        datetime.fromisoformat(ts)
    except ValueError:
        raise LedgerTorn(f"LEDGER TORN:{where} unparseable ts {ts!r}")
    if writer_id != SOLE_WRITER:
        raise LedgerTorn(
            f"LEDGER TORN:{where} writer id {writer_id!r} != sole writer {SOLE_WRITER!r}"
        )
    if kind not in KINDS:
        raise LedgerTorn(f"LEDGER TORN:{where} kind {kind!r} not in allowlist")
    if not item_id:
        raise LedgerTorn(f"LEDGER TORN:{where} empty item_id")
    if not SHA_RE.match(sha256):
        raise LedgerTorn(f"LEDGER TORN:{where} sha256 is not 64 lowercase hex")
    return fields


def read_and_validate(path):
    """Return the list of validated rows. Raise LedgerTorn on any defect."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()
    if content == "":
        return []
    if not content.endswith("\n"):
        raise LedgerTorn("LEDGER TORN: last line has no trailing newline (torn write)")
    rows = []
    for i, line in enumerate(content.splitlines(), start=1):
        rows.append(validate_row(line.split("\t"), lineno=i))
    return rows


def clean_field(name, value):
    if value is None or value == "":
        raise ValueError(f"{name} must not be empty")
    if "\t" in value or "\n" in value or "\r" in value:
        raise ValueError(f"{name} must not contain tab or newline")
    return value


def append(ledger_path, writer_id, kind, item_id, sha256, note):
    # Writer-id check first: a second distinct writer is rejected outright.
    if writer_id != SOLE_WRITER:
        print(
            f"REJECTED: writer id {writer_id!r} is not the sole writer {SOLE_WRITER!r}",
            file=sys.stderr,
        )
        return 2
    if kind not in KINDS:
        print(f"REJECTED: kind {kind!r} not in allowlist {list(KINDS)}", file=sys.stderr)
        return 2
    try:
        item_id = clean_field("item_id", item_id)
        note = clean_field("note", note)
    except ValueError as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 2
    if not SHA_RE.match(sha256 or ""):
        print("REJECTED: sha256 must be 64 lowercase hex characters", file=sys.stderr)
        return 2

    os.makedirs(os.path.dirname(os.path.abspath(ledger_path)), exist_ok=True)
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    row = "\t".join([ts, writer_id, kind, item_id, sha256, note]) + "\n"

    fh = open(ledger_path, "a+", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        fh.seek(0)
        content = fh.read()
        if content:
            if not content.endswith("\n"):
                print("LEDGER TORN: last line has no trailing newline", file=sys.stderr)
                return 3
            for i, line in enumerate(content.splitlines(), start=1):
                try:
                    validate_row(line.split("\t"), lineno=i)
                except LedgerTorn as exc:
                    print(str(exc), file=sys.stderr)
                    return 3
        fh.seek(0, os.SEEK_END)
        fh.write(row)
        fh.flush()
        os.fsync(fh.fileno())
    finally:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()
    print(row, end="")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Append one row to the Motion Ledger.")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--writer-id", required=True)
    ap.add_argument("--kind", required=True)
    ap.add_argument("--item-id", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--note", required=True)
    args = ap.parse_args(argv)
    return append(
        args.ledger, args.writer_id, args.kind, args.item_id, args.sha256, args.note
    )


if __name__ == "__main__":
    sys.exit(main())
