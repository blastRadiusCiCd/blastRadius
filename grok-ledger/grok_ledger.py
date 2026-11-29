#!/usr/bin/env python3
"""Unified spend ledger + brake for paid model routes.

One append-only ledger every route writes to, a month-to-date reader,
and a brake check a route calls before firing.

Ledger line: {"ts", "route", "passes", "cost_usd", "note"}
Ledger path: env SPEND_LEDGER_FILE, else ../../spend-ledger.jsonl
relative to this file (the toolshop root), so the data survives
version swaps of this tool.
Caps: env SPEND_LEDGER_CAP_USD (default 100.0) and
SPEND_LEDGER_INFLECTION_USD (default 75.0).

Subcommands:
  record --route R --passes N --cost USD [--note T]
  report [--month YYYY-MM]
  brake  [--cost USD]     exit 1 = DENY (month-to-date at/over cap,
                          or this spend would cross it); else exit 0
                          and prints GO (burn) or TRICKLE (at/over the
                          inflection point).
"""
import argparse, json, os, sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LEDGER = Path(__file__).resolve().parent.parent.parent / "spend-ledger.jsonl"


def ledger_path():
    return Path(os.environ.get("SPEND_LEDGER_FILE", str(DEFAULT_LEDGER)))


def cap():
    return float(os.environ.get("SPEND_LEDGER_CAP_USD", "100.0"))


def inflection():
    return float(os.environ.get("SPEND_LEDGER_INFLECTION_USD", "75.0"))


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def current_month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def read_records(month=None):
    path = ledger_path()
    records = []
    if not path.is_file():
        return records
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            rec = json.loads(ln)
        except Exception:
            continue
        if month and not str(rec.get("ts", "")).startswith(month):
            continue
        records.append(rec)
    return records


def month_total(month=None):
    return sum(float(r.get("cost_usd", 0)) for r in read_records(month))


def cmd_record(a):
    if a.passes < 0:
        print("passes must be >= 0", file=sys.stderr)
        return 2
    if a.cost < 0:
        print("cost must be >= 0", file=sys.stderr)
        return 2
    rec = {"ts": now_iso(), "route": a.route, "passes": a.passes,
           "cost_usd": round(float(a.cost), 6), "note": a.note or ""}
    path = ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"RECORDED route={a.route} passes={a.passes} "
          f"cost={a.cost:.4f} mtd={month_total():.4f}")
    return 0


def cmd_report(a):
    month = a.month or current_month()
    records = read_records(month)
    total = sum(float(r.get("cost_usd", 0)) for r in records)
    passes = sum(int(r.get("passes", 0)) for r in records)
    by_route = {}
    for r in records:
        agg = by_route.setdefault(r.get("route", "?"),
                                  {"passes": 0, "cost_usd": 0.0})
        agg["passes"] += int(r.get("passes", 0))
        agg["cost_usd"] += float(r.get("cost_usd", 0))
    print(f"MONTH {month}")
    for route in sorted(by_route):
        agg = by_route[route]
        print(f"ROUTE {route} passes={agg['passes']} cost={agg['cost_usd']:.4f}")
    print(f"TOTAL passes={passes} cost={total:.4f}")
    print(f"HEADROOM {cap() - total:.4f}")
    print(f"INFLECTION {inflection():.2f} CAP {cap():.2f}")
    mode = "STOP" if total >= cap() else ("TRICKLE" if total >= inflection()
                                           else "BURN")
    print(f"MODE {mode}")
    return 0


def cmd_brake(a):
    total = month_total()
    projected = total + (a.cost or 0.0)
    if total >= cap() or projected > cap():
        print(f"BRAKE DENY mtd={total:.4f} projected={projected:.4f} "
              f"cap={cap():.2f}")
        return 1
    if total >= inflection():
        print(f"BRAKE TRICKLE mtd={total:.4f} inflection={inflection():.2f} "
              f"cap={cap():.2f}")
        return 0
    print(f"BRAKE GO mtd={total:.4f} inflection={inflection():.2f} "
          f"cap={cap():.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="unified spend ledger + brake")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("record")
    pr.add_argument("--route", required=True)
    pr.add_argument("--passes", type=int, required=True)
    pr.add_argument("--cost", type=float, required=True)
    pr.add_argument("--note", default="")
    pp = sub.add_parser("report")
    pp.add_argument("--month", default=None)
    pb = sub.add_parser("brake")
    pb.add_argument("--cost", type=float, default=0.0)
    a = ap.parse_args()
    if a.cmd == "record":
        return cmd_record(a)
    if a.cmd == "report":
        return cmd_report(a)
    if a.cmd == "brake":
        return cmd_brake(a)
    return 2


if __name__ == "__main__":
    sys.exit(main())
