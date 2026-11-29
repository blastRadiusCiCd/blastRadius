#!/usr/bin/env python3
"""registers_sync.py — the messenger tool for Sheets 2 and 3 of the
Blast Radius Imperatives workbook.

Sheet2 = the PERSONA ROSTER (Sheet1 row 4 depends on it). Sheet3 = the
BUILD REGISTER: CONSTRUCTION (state parameters) + TOOLSHOP (generated
from the live toolshop REGISTRY) + PEN (generated from live pen
listings at every run — never copied forward by hand).

Field lists and definitions were ratified by Grok on 2026-11-28
(agent-system-notes/imperatives/FIELD-DESIGN.md): capacity is the
binding ceiling in its native unit, never converted; used % and
available % are COMPUTED by this tool only, and show "—" whenever the
ratified conditions are not all met (UNCAPPED unit, capacity not a
positive number, used not a number, ceiling DISPUTED, or period
blank). A probe that finds nothing fails the run loud BEFORE any
write: the tool never invents a status.

Transport: the ymfm Drive worker client ONLY (via imperatives_sync).
This tool never calls the Muse connector / hatch_gws_cli.

Modes:
  read              download the workbook and dump every non-empty
                    cell of every tab as JSON
  apply [--state P] write the registers from the state parameters +
                    live probes -> upload via client update (same
                    file_id) -> re-download -> verify every intended
                    cell, verify no stale cells remain in Sheet2/3,
                    verify Sheet1 is untouched, verify no duplicate
  sync  [--state P] same code path as apply; the refresh run.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imperatives_sync as base

DEFAULT_STATE = os.path.join(HERE, "registers-state.json")
REGISTRY = os.path.expanduser("~/workspace/toolshop/REGISTRY.json")
PEN_INPUT = "1pgYpmRxCLQ5fbz1hwjEC1sy3cAM_nNAH"
PEN_OUTPUT = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"
CST = ZoneInfo("America/Chicago")

SHEET2_STATES = {"active", "dark", "confined", "dormant", "benched", "retired", "removed"}
CONSTRUCTION_STATES = {"NOT STARTED", "DRAFT", "BUILT-UNVERIFIED", "READY",
                       "LIVE", "HELD", "BLOCKED", "RETIRED", "UNKNOWN",
                       "DESIGN OWED"}
PEN_STATES = {"FILED", "RESULT-FILED", "UNKNOWN"}


def col_letter(i):
    s = ""
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def fmt_time(iso):
    """'2026-11-28T21:12:13.429Z' -> '2026-11-28 15:12 CST'"""
    if not iso:
        return "UNKNOWN"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.astimezone(CST).strftime("%Y-%m-%d %H:%M CST")
    except Exception:
        return iso


def now_cst():
    return datetime.now(CST).strftime("%Y-%m-%d %H:%M CST")


def coerce_num(v):
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        s = v.strip()
        try:
            return int(s)
        except ValueError:
            try:
                return float(s)
            except ValueError:
                return v
    return v


# ---------------- probes ----------------

def probe_registry_tools():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    found = []

    def walk(o):
        if isinstance(o, dict):
            if "id" in o and "tool" in o:
                found.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(reg)
    rows = []
    for e in found:
        battery = e.get("battery") or "NONE"
        dest = ", ".join(e.get("destinations") or []) or "UNKNOWN"
        # Owner: the toolshop is phone-side; every registered tool is
        # built and maintained by the phone-side dispatcher (Phoenix).
        # Last movement: newest mtime under the tool's own path.
        tpath = os.path.expanduser("~/workspace/toolshop/%s" % e["tool"])
        mt = None
        if os.path.isfile(tpath):
            mt = os.path.getmtime(tpath)
        elif os.path.isdir(tpath):
            for root, _dirs, files in os.walk(tpath):
                for fn in files:
                    t = os.path.getmtime(os.path.join(root, fn))
                    mt = t if mt is None or t > mt else mt
        last_move = (datetime.fromtimestamp(mt, CST).strftime(
            "%Y-%m-%d %H:%M CST") if mt else "UNKNOWN")
        rows.append({
            "section": "TOOLSHOP",
            "item": e["id"],
            "state": "LIVE",
            "evidence": "toolshop/REGISTRY.json (live probe at this run); "
                        "destinations: %s" % dest,
            "battery": battery,
            "owner": "Phoenix",
            "last_movement": last_move,
            "gap": ("Registered tool; battery on record in REGISTRY"
                    if battery != "NONE" else
                    "No battery record in REGISTRY — battery owed before reliance"),
            "address": "toolshop/%s" % e["tool"],
        })
    return rows


def _verdict_of(file_id, td):
    path = os.path.join(td, "result.json")
    try:
        base.client_get(file_id, path)
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except Exception:
        return "IN HAND (fetch failed)"
    try:
        data = json.loads(text)

        def find(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.lower() == "verdict" and isinstance(v, str) and v:
                        return v
                for v in o.values():
                    r = find(v)
                    if r:
                        return r
            elif isinstance(o, list):
                for v in o:
                    r = find(v)
                    if r:
                        return r
            return None

        v = find(data)
        if v:
            return v
    except Exception:
        pass
    m = re.search(r'VERDICT[=:\s]*"?([A-Z][A-Z-]+)', text)
    return m.group(1) if m else "IN HAND (verdict unparsed)"


def probe_pen(overrides, td):
    inp = base.client("list", "--folder", PEN_INPUT).get("files", [])
    out = base.client("list", "--folder", PEN_OUTPUT).get("files", [])
    in_names = {f.get("Name") for f in inp}
    sidecar = {}   # package name -> (class, modtime)
    results = {}   # ARCH number -> (file, modtime)
    for f in out:
        n = f.get("Name") or ""
        if n.startswith("CLASSIFIED-") and n.endswith(".json"):
            # name form: CLASSIFIED-<CLASS>-<packagename>.json
            body = n[len("CLASSIFIED-"):-len(".json")]
            for name in in_names:
                if body.endswith("-" + name):
                    sidecar[name] = (body[: -len("-" + name)],
                                     f.get("ModTime"))
                    break
        m = re.match(r"(ARCH-\d+)-RESULT", n)
        if m:
            prev = results.get(m.group(1))
            if prev is None or (f.get("ModTime") or "") > (prev[0].get("ModTime") or ""):
                results[m.group(1)] = (f, f.get("ModTime"))
    rows = []
    movements = []
    for f in sorted(inp, key=lambda x: x.get("Name") or ""):
        name = f.get("Name")
        times = [f.get("ModTime")]
        cls, cls_t = sidecar.get(name, ("NONE", None))
        if cls_t:
            times.append(cls_t)
        m = re.match(r"(ARCH-\d+)", name or "")
        res = results.get(m.group(1)) if m else None
        if res:
            times.append(res[1])
        last = max(t for t in times if t)
        movements.append(last)
        ov = overrides.get(name, {})
        # Work-side liveness: the newest INTAKE-ALIVE heartbeat in OUTPUT
        # is the receiver working signal; carry it on every open row so
        # "assigned" and "being worked" are both visible in the register.
        hb = max((f.get("ModTime") for f in out
                  if (f.get("Name") or "").startswith("INTAKE-ALIVE")),
                 default=None)
        hb_note = ("; work-side intake heartbeat %s" % fmt_time(hb)) if hb else ""
        if res:
            state = "RESULT-FILED"
            disposition = _verdict_of(res[0].get("ID"), td)
            gap = ov.get("gap", "")
        elif name.startswith("ARCH-"):
            state = "FILED"
            disposition = ""
            gap = ov.get("gap", "Return pending in pen OUTPUT") + hb_note
        else:
            state = "FILED"
            disposition = ""
            gap = ov.get("gap", "") + hb_note
        rows.append({
            "section": "PEN",
            "item": name,
            "state": state,
            "evidence": "Pen INPUT/OUTPUT listings (live probe at this run)",
            "battery": "NONE",
            "owner": ov.get("owner",
                            "Rex" if name.startswith("ARCH-") else "Phoenix"),
            "last_movement": fmt_time(last),
            "gap": gap,
            "address": f.get("ID"),
            "classification": cls,
            "disposition": disposition,
        })
    non_hb = [f.get("ModTime") for f in inp + out
              if f.get("ModTime")
              and not (f.get("Name") or "").startswith(
                  ("INTAKE-ALIVE", "LEDGER-HEARTBEAT"))]
    facts = {"pen_last_movement": fmt_time(max(non_hb)) if non_hb else "UNKNOWN"}
    return rows, facts


# ---------------- build ----------------

def compute_percents(unit, capacity, used, ceiling_status, period):
    """Grok's ratified rule (FIELD-DESIGN.md). Returns (used%, avail%)
    or ('—', '—') whenever any condition fails."""
    cap = coerce_num(capacity)
    use = coerce_num(used)
    if unit == "UNCAPPED":
        return "—", "—"
    if not isinstance(cap, (int, float)) or cap <= 0:
        return "—", "—"
    if not isinstance(use, (int, float)):
        return "—", "—"
    if ceiling_status == "DISPUTED":
        return "—", "—"
    if not period or not str(period).strip():
        return "—", "—"
    u = round(use / cap * 100, 1)
    return u, round(100 - u, 1)


def build_sheet2(state, facts):
    headers = state["sheet2"]["headers"]
    grid = {}
    for ci, h in enumerate(headers, start=1):
        grid[(1, col_letter(ci))] = h
    for ri, raw in enumerate(state["sheet2"]["rows"], start=2):
        vals = []
        for v in raw:
            if isinstance(v, str) and "{" in v:
                v = base.render(v, facts)
            vals.append(coerce_num(v) if isinstance(v, str) else v)
        by = {col_letter(ci): vals[ci - 1] if ci - 1 < len(vals) else None
              for ci in range(1, len(headers) + 1)}
        used_pct, avail_pct = compute_percents(
            by.get("H"), by.get("I"), by.get("J"), by.get("P"), by.get("G"))
        by["K"] = used_pct
        by["L"] = avail_pct
        for letter, v in by.items():
            if v is not None and v != "":
                grid[(ri, letter)] = v
    return grid


def build_sheet3(state, facts, tool_rows, pen_rows, stamp):
    headers = state["sheet3"]["headers"]
    keys = ["section", "item", "state", "evidence", "battery", "owner",
            "last_movement", "gap", "address", "asof", "classification",
            "disposition"]
    grid = {}
    for ci, h in enumerate(headers, start=1):
        grid[(1, col_letter(ci))] = h
    ri = 2
    for raw in state["sheet3"]["rows"]:
        vals = []
        for v in raw:
            if isinstance(v, str) and "{" in v:
                v = base.render(v, facts)
            vals.append(v)
        row = dict(zip(keys, vals + [None] * (len(keys) - len(vals))))
        row["asof"] = stamp
        for ci, k in enumerate(keys, start=1):
            v = row.get(k)
            if v is not None and v != "":
                grid[(ri, col_letter(ci))] = v
        ri += 1
    for gen in tool_rows + pen_rows:
        row = dict(gen)
        row["asof"] = stamp
        for ci, k in enumerate(keys, start=1):
            v = row.get(k)
            if v is not None and v != "":
                grid[(ri, col_letter(ci))] = v
        ri += 1
    return grid


# ---------------- commands ----------------

def cmd_read(state):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "sheet.xlsx")
        base.client_get(state["file_id"], path)
        print(json.dumps(base.dump_sheet(path), indent=1, ensure_ascii=False))
    return 0


def _cells_match(want, got):
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        return abs(float(want) - float(got)) < 1e-9
    return want == got


def cmd_apply(state, mode):
    facts, missing = base.run_probes()
    if missing:
        print(json.dumps({"ok": False, "mode": mode,
                          "error": "sheet probes found nothing: %s" % missing}))
        return 3
    stamp = now_cst()
    with tempfile.TemporaryDirectory() as td:
        try:
            tool_rows = probe_registry_tools()
            pen_rows, pen_facts = probe_pen(state.get("pen_overrides", {}), td)
        except Exception as e:
            print(json.dumps({"ok": False, "mode": mode,
                              "error": "register probe failed: %s" % e}))
            return 3
        facts.update(pen_facts)
        try:
            grid2 = build_sheet2(state, facts)
            grid3 = build_sheet3(state, facts, tool_rows, pen_rows, stamp)
        except KeyError as e:
            print(json.dumps({"ok": False, "mode": mode,
                              "error": "unresolved placeholder %s" % e}))
            return 3

        import openpyxl
        path = os.path.join(td, "sheet.xlsx")
        base.client_get(state["file_id"], path)
        before = base.dump_sheet(path)
        wb = openpyxl.load_workbook(path)
        for sheet_name, grid in (("Sheet2", grid2), ("Sheet3", grid3)):
            ws = wb[sheet_name]
            current = before.get(sheet_name, {})
            intended_coords = {"%s%d" % (c, r) for (r, c) in grid}
            for coord in current:
                if coord not in intended_coords:
                    ws[coord] = None
            for (r, c), v in grid.items():
                ws["%s%d" % (c, r)] = v
        wb.save(path)
        base.client_update(state.get("folder_id", "root"),
                           state["file_id"], path)

        back = os.path.join(td, "back.xlsx")
        base.client_get(state["file_id"], back)
        after = base.dump_sheet(back)
        bad = []
        for sheet_name, grid in (("Sheet2", grid2), ("Sheet3", grid3)):
            cells = after.get(sheet_name, {})
            for (r, c), v in grid.items():
                got = cells.get("%s%d" % (c, r))
                if not _cells_match(v, got):
                    bad.append({"sheet": sheet_name, "cell": "%s%d" % (c, r),
                                "want": v, "got": got})
            extra = [coord for coord in cells
                     if coord not in {"%s%d" % (c, r) for (r, c) in grid}]
            for coord in extra:
                bad.append({"sheet": sheet_name, "cell": coord,
                            "want": None, "got": cells[coord]})
        sheet1_ok = after.get("Sheet1", {}) == before.get("Sheet1", {})
        listing = base.client("list", "--folder",
                              state.get("folder_id", "root"))
        same_name = [f for f in listing.get("files", [])
                     if f.get("Name") == base.SHEET_NAME]
        dup_ok = (len(same_name) == 1
                  and same_name[0].get("ID") == state["file_id"])
        report = {"ok": not bad and dup_ok and sheet1_ok, "mode": mode,
                  "probes": facts, "as_of": stamp,
                  "sheet2_cells": len(grid2), "sheet3_cells": len(grid3),
                  "sheet3_rows": {"construction":
                                  len(state["sheet3"]["rows"]),
                                  "toolshop": len(tool_rows),
                                  "pen": len(pen_rows)},
                  "mismatches": bad, "sheet1_untouched": sheet1_ok,
                  "duplicate_check_ok": dup_ok}
        print(json.dumps(report, indent=1, ensure_ascii=False))
        return 0 if report["ok"] else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["read", "apply", "sync"])
    ap.add_argument("--state", default=DEFAULT_STATE)
    a = ap.parse_args()
    with open(a.state, encoding="utf-8") as f:
        state = json.load(f)
    if a.mode == "read":
        return cmd_read(state)
    return cmd_apply(state, a.mode)


if __name__ == "__main__":
    sys.exit(main())
