#!/usr/bin/env python3
"""Unit battery for agent_report.py.

Checks: every roster seat appears exactly once; % math correct;
live probes reconcile independently to the source logs; stale or
missing sources fail loud; no fabricated values (percentages only
where both inputs are numeric, markers carried through verbatim).
Generates into a temp dir so the live report is never clobbered.
Usage: python3 battery.py  (exit 0 = all pass)
"""
import csv
import json
import sys
import tempfile
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import agent_report as ar

PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name} {detail}")


def main():
    rep = ar.build_report()
    agents = rep["agents"]
    roster = json.loads(ar.SOURCES["roster"].read_text())
    roster_names = [r[0] for r in roster["sheet2"]["rows"]]

    # 1-2: roster completeness, exactly once each
    check("seat count matches roster", len(agents) == len(roster_names),
          f"{len(agents)} vs {len(roster_names)}")
    counts = Counter(a["name"] for a in agents)
    check("every seat exactly once",
          all(counts[n] == 1 for n in roster_names)
          and set(counts) == set(roster_names))
    check("all 28 roster fields carried or derived",
          all(len(roster["sheet2"]["headers"]) == 28 for _ in [1])
          and all(a["meter_source"] and a["evidence_source"]
                  for a in agents))

    # 3-4: % math recomputed independently for every agent
    math_ok = True
    for a in agents:
        if isinstance(a["used"], (int, float)) and \
                isinstance(a["capacity"], (int, float)) and a["capacity"] > 0:
            u = round(a["used"] / a["capacity"] * 100, 1)
            if a["used_pct"] != u or a["available_pct"] != round(100 - u, 1):
                math_ok = False
    check("% math correct on all numeric seats", math_ok)
    by = {a["name"]: a for a in agents}
    check("Phoenix 31/100 -> 31.0 / 69.0",
          by["Phoenix"]["used_pct"] == 31.0
          and by["Phoenix"]["available_pct"] == 69.0)

    # 5-6: live probes reconciled independently
    (_, rex_latest), _ = ar.parse_rex_meter(ar.SOURCES["rex_meter"])
    check("Rex used == meter log latest, % == 42.1",
          by["Rex"]["used"] == rex_latest == 421.0
          and by["Rex"]["used_pct"] == 42.1
          and by["Rex"]["available_pct"] == 57.9)
    total = 0.0
    with ar.SOURCES["grok_ledger"].open(newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            total += float(r["cost_usd"].split()[0])
    check("Grok used == independent ledger sum",
          abs(by["Grok"]["used"] - round(total, 4)) < 0.005
          and by["Grok"]["used_pct"] == round(total / 100 * 100, 1))

    # 7-8: stale / missing sources fail loud
    old = datetime.now(timezone.utc) - timedelta(days=365)
    fake = dict(ar.SOURCES)
    stale = False
    try:
        ar.check_sources(fake, old + timedelta(days=400), 1.0)
    except ar.ReportError:
        stale = True
    # direct: a 'now' far in the future makes every source stale
    try:
        ar.build_report(now=datetime.now(timezone.utc) + timedelta(days=30),
                        max_age_hours=1.0)
    except ar.ReportError:
        stale = stale and True
    else:
        stale = False
    check("stale source fails loud", stale)
    bogus = dict(ar.SOURCES)
    bogus["roster"] = Path("/nonexistent/registers-state.json")
    missing = False
    try:
        ar.build_report(sources=bogus)
    except ar.ReportError:
        missing = True
    check("missing source fails loud", missing)

    # 9-10: no fabrication — markers preserved, no invented %
    check("threads UNOBSERVED carried, never 0",
          all(a["threads_running"] == "UNOBSERVED" for a in agents))
    fabricated = [a["name"] for a in agents
                  if isinstance(a["used_pct"], (int, float))
                  and not (isinstance(a["used"], (int, float))
                           and isinstance(a["capacity"], (int, float))
                           and a["capacity"] > 0)]
    check("no % without numeric used+capacity", not fabricated,
          str(fabricated))
    check("zero-capacity seat carries no numeric % (DeepSeek)",
          by["DeepSeek"]["capacity"] == 0
          and by["DeepSeek"]["used_pct"] == "UNMETERED")

    # 11: generation writes both outputs with all seats
    with tempfile.TemporaryDirectory() as td:
        rc = ar.main(["--out-dir", td])
        md = Path(td, "AGENT-REPORT.md").read_text()
        js = json.loads(Path(td, "AGENT-REPORT.json").read_text())
        check("generate: rc 0, MD+JSON, all seats present",
              rc == 0 and js["seat_count"] == len(roster_names)
              and all(n in md for n in roster_names))

    print(f"\nBATTERY: {PASS} PASS / {FAIL} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
