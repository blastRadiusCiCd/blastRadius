#!/usr/bin/env python3
"""Per-item usage meter for the second executor's Copilot work.

Manual/log-fed: there is no API meter source available for this seat, so
usage rows are appended by hand (or from a log extract) and the tool keeps
the running total. One JSONL row per usage event:

    {"item": "...", "ts": "<ISO-8601>", "units": <number>,
     "session": "<repo/session id or null>", "note": "<free text>"}

Units are credits when the source provides credits, tokens when it
provides tokens; the unit kind is whatever the feeder supplies and is
recorded in the note when it matters. The credits reset for this seat is
2026-11-30 18:00 America/Chicago (register figure).

Commands:
    append  --item ID --units N [--session S] [--note T] [--ts ISO]
    report  [--pool N] [--format text|json]
    setpool --credits N        persist the credit-pool figure for reports

Options:
    --ledger PATH   ledger file (default: usage-ledger.jsonl beside this tool)
"""
import argparse
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEDGER = os.path.join(HERE, "usage-ledger.jsonl")
POOL_FILE = os.path.join(HERE, "pool.json")
TZ = ZoneInfo("America/Chicago")
RESET_AT = datetime(2026, 11, 30, 18, 0, 0, tzinfo=TZ)


def now_local():
    return datetime.now(TZ)


def load_rows(ledger):
    rows = []
    if os.path.exists(ledger):
        with open(ledger, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def load_pool(args):
    if getattr(args, "pool", None) is not None:
        return args.pool
    if os.path.exists(POOL_FILE):
        try:
            with open(POOL_FILE, encoding="utf-8") as fh:
                return json.load(fh).get("credits")
        except (ValueError, OSError):
            return None
    return None


def cmd_append(args):
    if args.units is None or args.units <= 0:
        print("REFUSED: units must be a positive number", file=sys.stderr)
        return 2
    if not args.item:
        print("REFUSED: --item is required", file=sys.stderr)
        return 2
    ts = args.ts or now_local().isoformat(timespec="seconds")
    row = {
        "item": args.item,
        "ts": ts,
        "units": args.units,
        "session": args.session,
        "note": args.note or "",
    }
    with open(args.ledger, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    total = sum(r["units"] for r in load_rows(args.ledger))
    print(f"appended: {args.item} +{args.units} (running total {total})")
    return 0


def summarize(rows):
    per_item = {}
    for r in rows:
        slot = per_item.setdefault(
            r["item"], {"item": r["item"], "entries": 0, "units": 0, "last_ts": ""})
        slot["entries"] += 1
        slot["units"] += r["units"]
        if r["ts"] > slot["last_ts"]:
            slot["last_ts"] = r["ts"]
    items = sorted(per_item.values(), key=lambda s: s["item"])
    return items, sum(r["units"] for r in rows)


def cmd_report(args):
    rows = load_rows(args.ledger)
    items, total = summarize(rows)
    pool = load_pool(args)
    remaining = (pool - total) if pool is not None else None
    exhausted = pool is not None and total >= pool
    now = now_local()
    reset_passed = now >= RESET_AT
    report = {
        "items": items,
        "entries": len(rows),
        "running_total": total,
        "pool": pool,
        "remaining": remaining,
        "credits_exhausted": exhausted,
        "credits_reset_at": RESET_AT.isoformat(),
        "reset_passed": reset_passed,
    }
    if args.format == "json":
        print(json.dumps(report, indent=2))
        return 0
    print("PER-ITEM USAGE")
    print(f"{'item':<28} {'entries':>7} {'units':>10}  last")
    for s in items:
        print(f"{s['item']:<28} {s['entries']:>7} {s['units']:>10}  {s['last_ts']}")
    if not items:
        print("(no usage rows yet)")
    print(f"RUNNING TOTAL: {total} units across {len(rows)} entries")
    if pool is not None:
        print(f"Credit pool: {pool} | remaining: {remaining}")
        if exhausted:
            print("*** CREDITS EXHAUSTED ***")
    else:
        print("Credit pool: not supplied (pass --pool N or run setpool)")
    when = "passed" if reset_passed else "at"
    print(f"Credits reset {when} {RESET_AT.strftime('%Y-%m-%d %H:%M %Z')}"
          + (" - pool figure may be stale" if reset_passed else ""))
    return 0


def cmd_setpool(args):
    if args.credits is None or args.credits < 0:
        print("REFUSED: credits must be a non-negative number", file=sys.stderr)
        return 2
    with open(POOL_FILE, "w", encoding="utf-8") as fh:
        json.dump({"credits": args.credits,
                   "set_at": now_local().isoformat(timespec="seconds")}, fh)
        fh.write("\n")
    print(f"pool set: {args.credits} credits")
    return 0


def num(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Per-item usage meter (manual/log-fed)")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_app = sub.add_parser("append", help="append one usage row")
    p_app.add_argument("--item", required=True)
    p_app.add_argument("--units", required=True, type=num)
    p_app.add_argument("--session")
    p_app.add_argument("--note", default="")
    p_app.add_argument("--ts")
    p_app.set_defaults(fn=cmd_append)

    p_rep = sub.add_parser("report", help="per-item table + totals")
    p_rep.add_argument("--pool", type=num)
    p_rep.add_argument("--format", choices=["text", "json"], default="text")
    p_rep.set_defaults(fn=cmd_report)

    p_pool = sub.add_parser("setpool", help="persist the credit-pool figure")
    p_pool.add_argument("--credits", required=True, type=num)
    p_pool.set_defaults(fn=cmd_setpool)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
