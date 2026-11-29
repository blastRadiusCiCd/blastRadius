#!/usr/bin/env python3
"""Read-only status for the Motion Ledger.

Prints row count by kind, the last row, and the watermark age
(now minus the last row's timestamp). Exits non-zero on a torn
or invalid ledger. Never writes to the ledger.
"""
import argparse
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ledger_append import DEFAULT_LEDGER, KINDS, LedgerTorn, read_and_validate


def main(argv=None):
    ap = argparse.ArgumentParser(description="Motion Ledger status (read-only).")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    args = ap.parse_args(argv)

    try:
        rows = read_and_validate(args.ledger)
    except LedgerTorn as exc:
        print(str(exc), file=sys.stderr)
        return 3

    counts = {kind: 0 for kind in KINDS}
    for row in rows:
        counts[row[2]] += 1

    print(f"ledger: {args.ledger}")
    print(f"rows_total: {len(rows)}")
    for kind in KINDS:
        print(f"rows_{kind}: {counts[kind]}")
    if rows:
        last = rows[-1]
        print("last_row: " + "\t".join(last))
        last_ts = datetime.fromisoformat(last[0])
        age = datetime.now().astimezone() - last_ts
        print(f"watermark_age_seconds: {age.total_seconds():.0f}")
        print(f"watermark_age: {age}")
    else:
        print("last_row: NONE")
        print("watermark_age_seconds: NONE")
        print("watermark_age: NONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
