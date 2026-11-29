#!/usr/bin/env python3
"""Battery for registers_sync.py: ratified field lists, percent
computation under Grok's rule, status/state vocabulary legality,
score discipline, registry + pen row derivation (pen derivation runs
against fixture listings — no network). The LIVE battery (apply ->
read-back verify -> sync x2 no-drift) is run through the tool itself
and recorded in the toolshop REGISTRY entry + the run report.
Run: python3 battery_registers.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import registers_sync as tool
import imperatives_sync as base

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


with open(os.path.join(HERE, "registers-state.json"), encoding="utf-8") as f:
    state = json.load(f)
check("state names the live file_id",
      state["file_id"] == "1CZOjNi_d3ju-_ZPtLK3Eb70hMIIIL5Zzuwb1SWchCNU")
check("sheet2 has the 28 ratified headers",
      len(state["sheet2"]["headers"]) == 28)
check("sheet3 has the 12 ratified headers",
      len(state["sheet3"]["headers"]) == 12)

seats = state["sheet2"]["rows"]
check("roster covers exactly 12 seats", len(seats) == 12)
names = [r[0] for r in seats]
for want in ("Phoenix", "Rex", "Grok", "Groq", "Cami", "Logan", "Nova",
             "Kimi", "DeepSeek", "Copilot"):
    check("seat present: %s" % want, any(want in n for n in names))
check("dark/benched/retired seats are on the roster",
      sum(1 for r in seats if r[4] in ("dark", "benched", "retired",
                                       "confined", "dormant")) >= 6)
for r in seats:
    check("status legal: %s" % r[0], r[4] in tool.SHEET2_STATES)
    z, aa = r[25], r[26]
    check("value score disciplined: %s" % r[0],
          z in ("UNROUTED", "UNSCORED")
          or (isinstance(z, (int, float)) and 0 <= z <= 100))
    check("find score disciplined: %s" % r[0],
          aa in ("UNROUTED", "UNOBSERVED")
          or (isinstance(aa, (int, float)) and aa >= 0))
    check("threads never a fabricated number: %s" % r[0],
          r[12] == "UNOBSERVED" or isinstance(r[12], int)
          or (isinstance(r[12], str) and " observed" in r[12]))

P = tool.compute_percents
check("pct: Rex case 421/1000 ORDERED", P("USD", 1000, 421, "ORDERED", "p") == (42.1, 57.9))
check("pct: Phoenix case 31/100 OBSERVED", P("PCT_WEEKLY", 100, 31, "OBSERVED", "p") == (31.0, 69.0))
check("pct: DISPUTED ceiling refuses", P("USD", 100, 5, "DISPUTED", "p") == ("—", "—"))
check("pct: UNCAPPED refuses", P("UNCAPPED", None, "UNMETERED", "UNCAPPED", "p") == ("—", "—"))
check("pct: UNMETERED used refuses", P("CREDITS", 100, "UNMETERED", "ORDERED", "p") == ("—", "—"))
check("pct: zero capacity refuses", P("USD", 0, "UNMETERED", "OBSERVED", "p") == ("—", "—"))
check("pct: UNKNOWN capacity refuses", P("CREDITS", "UNKNOWN", "UNMETERED", "UNKNOWN", "p") == ("—", "—"))
check("pct: blank period refuses (Grok MISSED rule)", P("USD", 100, 5, "ORDERED", "") == ("—", "—"))

facts = {"rex_spend": "421", "rex_when": "2026-11-28 13:21",
         "grok_total": "5.28", "pen_last_movement": "2026-11-28 15:12 CST",
         "battery_pass": "4", "battery_fail": "3", "battery_notrun": "13",
         "pending_returns": "x"}
grid2 = tool.build_sheet2(state, facts)
check("sheet2 grid: header + 12 rows",
      max(r for r, _ in grid2) == 13 and grid2[(1, "A")] == "agent name")
check("sheet2 Rex used rendered from probe", grid2[(3, "J")] == 421)
check("sheet2 Rex used % computed", grid2[(3, "K")] == 42.1)
check("sheet2 Grok % refused (DISPUTED)", grid2[(4, "K")] == "—")
check("sheet2 Groq % refused (UNCAPPED)", grid2[(5, "K")] == "—")
check("no unresolved placeholder in sheet2 grid",
      all("{" not in str(v) for v in grid2.values()))

cons = state["sheet3"]["rows"]
check("construction rows = 14 (12 items, 5 and 11 split)", len(cons) == 14)
check("GOV-100 is the first construction row and LIVE",
      "GOV-100" in cons[0][1] and cons[0][2] == "LIVE")
seat_names = {n.split(" (")[0] for n in names} | {"TOM"}
for r in cons:
    check("construction state legal: %s" % r[1],
          r[2] in tool.CONSTRUCTION_STATES)
    check("construction owner is a roster name or UNKNOWN: %s" % r[1],
          r[5] == "UNKNOWN" or r[5] in seat_names or r[5] in names)
blocked = [r for r in cons if r[2] == "BLOCKED"]
check("every BLOCKED row carries gap text",
      all(r[7] and "BLOCKED on" in r[7] for r in blocked) and blocked)
held = [r for r in cons if r[2] == "HELD"]
check("HELD row exists (handshake)", len(held) == 1)

tool_rows = tool.probe_registry_tools()
check("toolshop derivation finds the registry tools", len(tool_rows) >= 18)
check("toolshop rows all LIVE with battery string or NONE",
      all(r["state"] == "LIVE" and r["battery"] for r in tool_rows))
check("imperatives_sync tool row owned by Phoenix",
      any(r["item"] == "imperatives_sync" and r["owner"] == "Phoenix"
          for r in tool_rows))

# pen derivation against fixture listings (no network)
real_client, real_get = base.client, base.client_get
IN = [{"Name": "ARCH-000999-PACKAGE.txt", "ID": "in999",
       "ModTime": "2026-11-28T20:00:00.000Z"},
      {"Name": "ARCH-000998-PACKAGE.txt", "ID": "in998",
       "ModTime": "2026-11-28T19:00:00.000Z"},
      {"Name": "CANARY-01.txt", "ID": "incan",
       "ModTime": "2026-11-26T10:00:00.000Z"}]
OUT = [{"Name": "CLASSIFIED-DIRECTIVE_PACKAGE-ARCH-000999-PACKAGE.txt.json",
        "ID": "cls999", "ModTime": "2026-11-28T20:05:00.000Z"},
       {"Name": "ARCH-000999-RESULT.json", "ID": "res999",
        "ModTime": "2026-11-28T20:10:00.000Z"},
       {"Name": "INTAKE-ALIVE-2026-11-28T20:11:00Z.txt", "ID": "hb",
        "ModTime": "2026-11-28T20:11:00.000Z"}]


def fake_client(*args, **kw):
    folder = args[args.index("--folder") + 1]
    return {"ok": True, "files": IN if folder == tool.PEN_INPUT else OUT}


def fake_get(file_id, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"verdict": "DONE"}')
    return {"ok": True}


base.client, base.client_get = fake_client, fake_get
try:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        pen_rows, pen_facts = tool.probe_pen(state.get("pen_overrides", {}), td)
finally:
    base.client, base.client_get = real_client, real_get
by_item = {r["item"]: r for r in pen_rows}
r999 = by_item["ARCH-000999-PACKAGE.txt"]
check("pen: RESULT in hand = RESULT-FILED", r999["state"] == "RESULT-FILED")
check("pen: classification joined from sidecar",
      r999["classification"] == "DIRECTIVE_PACKAGE")
check("pen: disposition read from the RESULT file",
      r999["disposition"] == "DONE")
check("pen: last movement is the latest artifact (CST)",
      r999["last_movement"] == "2026-11-28 14:10 CST")
r998 = by_item["ARCH-000998-PACKAGE.txt"]
check("pen: no RESULT = FILED with return-pending gap",
      r998["state"] == "FILED" and "Return pending" in r998["gap"])
check("pen: no sidecar = classification NONE",
      r998["classification"] == "NONE")
rcan = by_item["CANARY-01.txt"]
check("pen: override owner/gap applied to CANARY-01",
      rcan["owner"] == "Phoenix" and "CANARY-02" in rcan["gap"])
check("pen: generated states all legal",
      all(r["state"] in tool.PEN_STATES for r in pen_rows))
check("pen: heartbeat excluded from pen_last_movement",
      pen_facts["pen_last_movement"] == "2026-11-28 14:10 CST")

grid3 = tool.build_sheet3(state, facts, tool_rows, pen_rows, "STAMP")
check("sheet3 grid covers construction + toolshop + pen rows",
      max(r for r, _ in grid3) == 1 + len(cons) + len(tool_rows) + len(pen_rows))
check("sheet3 as-of stamped on every row",
      all(grid3[(r, "J")] == "STAMP"
          for r in range(2, 2 + len(cons) + len(tool_rows) + len(pen_rows))))
check("no unresolved placeholder in sheet3 grid",
      all("{" not in str(v) for v in grid3.values()))

print("BATTERY: %s" % ("ALL PASS" if not fails else "FAILURES %s" % fails))
sys.exit(1 if fails else 0)
