#!/usr/bin/env python3
"""Battery for imperatives_sync.py: probe parsers against the real
read-only status sources, template rendering, and intended-cell
coverage. No network, no Drive, no writes. The LIVE battery (apply ->
read-back verify -> sync x2 no-drift) is run through the tool itself
and recorded in the toolshop REGISTRY entry + the run report.
Run: python3 battery.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imperatives_sync as tool

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


facts, missing = tool.run_probes()
check("all probes resolve against live sources", not missing)
for key in ("rex_spend", "rex_when", "grok_total", "battery_pass",
            "battery_fail", "battery_notrun", "pending_returns"):
    check("probe fact present: %s" % key, key in facts)

with open(os.path.join(HERE, "state.json"), encoding="utf-8") as f:
    state = json.load(f)
check("state names the live file_id",
      state["file_id"] == "1CZOjNi_d3ju-_ZPtLK3Eb70hMIIIL5Zzuwb1SWchCNU")

intended = tool.build_intended(state, facts)
rows = sorted({r for r, _ in intended})
check("intended cells cover rows 2-9", rows == [2, 3, 4, 5, 6, 7, 8, 9])
for r in range(2, 10):
    for col in ("C", "D", "E", "F", "G", "H", "J"):
        check("row %d col %s intended" % (r, col), (r, col) in intended)
check("new row 8 carries its imperative text (A)",
      (8, "A") in intended and "Messenger tools" in intended[(8, "A")])
check("new row 9 carries imperative + rationale (A,B)",
      (9, "A") in intended and (9, "B") in intended)
check("no unresolved placeholder survives rendering",
      all("{" not in str(v) for v in intended.values()))
check("percent cells are integers 0-100",
      all(isinstance(intended[(r, "J")], int) and 0 <= intended[(r, "J")] <= 100
          for r in range(2, 10)))

print("BATTERY: %s" % ("ALL PASS" if not fails else "FAILURES %s" % fails))
sys.exit(1 if fails else 0)
