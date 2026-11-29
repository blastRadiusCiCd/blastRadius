#!/usr/bin/env python3
"""imperatives_sync.py — the messenger tool for the Blast Radius
Imperatives spreadsheet (Sheet 1).

Robb's messenger-tools rule (2026-11-28): reading and writing of the
sheet is done by TOOLS, not by hand. Phoenix and Grok only pass this
tool the right parameters. Grok supplies judgments; Phoenix supplies
reconciled parameters in the state file; THIS tool does every read
and every write of the live sheet.

Transport: the ymfm Drive worker client ONLY
(~/workspace/agent-system-notes/drive-worker-client.py — rclone on
ymfm under the owner's own Google sign-in). This tool never calls the
Muse connector / hatch_gws_cli, so no approval card can fire.

Modes:
  read              download the sheet through the client and dump
                    every non-empty cell of every tab as JSON
  apply [--state P] write the state file's cells into the sheet:
                    download fresh copy -> set exactly the cells the
                    state names -> upload via client update (same
                    file_id) -> re-download -> verify every intended
                    cell -> verify no duplicate file appeared
  sync  [--state P] same code path as apply; the refresh run. Status
                    (E) cells are re-rendered from LIVE source probes
                    at every run, so a sync picks up changed meter /
                    ledger / pool-log facts with no parameter edits.

Probes (live sources, read-only, phone-side):
  rex_spend / rex_when   agent-system-notes/rex-meter-log.md (last row)
  grok_total             agent-system-notes/grok-seat/spend-ledger.tsv
  battery_pass/fail/notrun  agent-system-notes/spine/BATTERY-RUN-2026-11-28.md
                            (fallback: pool-queue-log.md tally line)
  pending_returns        agent-system-notes/pool-queue-log.md (last
                         "Returns still pending for ..." line)

A probe that finds nothing fails the run loud (exit 3) BEFORE any
write: the tool never invents a status and never writes a cell with
an unresolved {placeholder}.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.expanduser(
    "~/workspace/agent-system-notes/drive-worker-client.py")
NOTES = os.path.expanduser("~/workspace/agent-system-notes")
DEFAULT_STATE = os.path.join(HERE, "state.json")
SHEET_NAME = "blastRadius Imperatives.xlsx"


def client(*args, timeout=300):
    r = subprocess.run([sys.executable, CLIENT, *args],
                       capture_output=True, text=True, timeout=timeout)
    try:
        out = json.loads(r.stdout)
    except Exception:
        raise RuntimeError("client %s returned non-JSON: %s %s"
                           % (args[0], r.stdout[-300:], r.stderr[-300:]))
    if not out.get("ok"):
        raise RuntimeError("client %s failed: %s" % (args[0], out))
    return out


def client_get(file_id, out_path):
    return client("get", "--file-id", file_id, "--out", out_path)


def client_update(folder_id, file_id, local_path):
    return client("update", "--folder", folder_id,
                  "--file-id", file_id, "--file", local_path)


# ---------------- probes ----------------

def _read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def probe_rex_meter():
    text = _read(os.path.join(NOTES, "rex-meter-log.md"))
    rows = re.findall(r"\|\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s*\|\s*\$(\d+)\s*\|",
                      text)
    if not rows:
        return None
    when, spend = rows[-1]
    return {"rex_when": when, "rex_spend": spend}


def probe_grok_total():
    text = _read(os.path.join(NOTES, "grok-seat", "spend-ledger.tsv"))
    total = 0.0
    seen = 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 6 or parts[5].strip() == "cost_usd":
            continue
        # ledger values are plain decimals, but at least one row carries
        # a decorated value ("0.71 EST") - clean it; a value that still
        # will not parse fails the probe loud, never a silent undercount.
        cleaned = parts[5].replace("$", "").replace("EST", "").strip()
        try:
            total += float(cleaned)
            seen += 1
        except ValueError:
            return None
    if not seen:
        return None
    return {"grok_total": "%.2f" % total}


def probe_battery():
    pat = r"PASS (\d+) / FAIL (\d+) / NOT-RUN (\d+)"
    for name in (os.path.join(NOTES, "spine", "BATTERY-RUN-2026-11-28.md"),
                 os.path.join(NOTES, "pool-queue-log.md")):
        try:
            hits = re.findall(pat, _read(name))
        except OSError:
            continue
        if hits:
            p, f, n = hits[-1]
            return {"battery_pass": p, "battery_fail": f,
                    "battery_notrun": n}
    return None


def probe_pending_returns():
    text = _read(os.path.join(NOTES, "pool-queue-log.md"))
    hits = re.findall(r"Returns still pending for (ARCH[^\n.]*)", text)
    if not hits:
        return None
    return {"pending_returns": hits[-1].strip().rstrip(")")}


PROBES = (probe_rex_meter, probe_grok_total, probe_battery,
          probe_pending_returns)


def run_probes():
    facts = {}
    missing = []
    for probe in PROBES:
        got = probe()
        if got is None:
            missing.append(probe.__name__)
        else:
            facts.update(got)
    return facts, missing


# ---------------- sheet IO ----------------

def dump_sheet(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    out = {}
    for ws in wb.worksheets:
        cells = {}
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and str(c.value).strip() != "":
                    cells[c.coordinate] = c.value
        out[ws.title] = cells
    return out


def render(text, facts):
    def sub(m):
        key = m.group(1)
        if key not in facts:
            raise KeyError(key)
        return str(facts[key])
    return re.sub(r"\{([a-z_]+)\}", sub, text)


def build_intended(state, facts):
    """{(row:int, col:str): value} from the state parameters, with E
    templates rendered against the live probe facts."""
    intended = {}
    for row_s, cols in state["rows"].items():
        row = int(row_s)
        for col, val in cols.items():
            if col == "E" and isinstance(val, str):
                val = render(val, facts)
            intended[(row, col)] = val
    return intended


def cmd_read(state):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "sheet.xlsx")
        client_get(state["file_id"], path)
        print(json.dumps(dump_sheet(path), indent=1, ensure_ascii=False))
    return 0


def cmd_apply(state, mode):
    facts, missing = run_probes()
    if missing:
        print(json.dumps({"ok": False, "mode": mode,
                          "error": "probes found nothing: %s" % missing}))
        return 3
    try:
        intended = build_intended(state, facts)
    except KeyError as e:
        print(json.dumps({"ok": False, "mode": mode,
                          "error": "unresolved placeholder %s" % e}))
        return 3

    import openpyxl
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "sheet.xlsx")
        client_get(state["file_id"], path)
        wb = openpyxl.load_workbook(path)
        ws = wb[state.get("sheet", "Sheet1")]
        for (row, col), val in intended.items():
            ws["%s%d" % (col, row)] = val
        wb.save(path)
        client_update(state.get("folder_id", "root"), state["file_id"], path)

        # verify: fresh download, every intended cell must match
        back = os.path.join(td, "back.xlsx")
        client_get(state["file_id"], back)
        dump = dump_sheet(back)
        sheet_cells = dump.get(state.get("sheet", "Sheet1"), {})
        bad = []
        for (row, col), val in intended.items():
            got = sheet_cells.get("%s%d" % (col, row))
            if col == "J":
                match = got is not None and int(got) == int(val)
            else:
                match = got == val
            if not match:
                bad.append({"cell": "%s%d" % (col, row),
                            "want": val, "got": got})
        # duplicate check: exactly one file of this name, with our id
        listing = client("list", "--folder",
                         state.get("folder_id", "root"))
        same_name = [f for f in listing.get("files", [])
                     if f.get("Name") == SHEET_NAME]
        dup_ok = (len(same_name) == 1
                  and same_name[0].get("ID") == state["file_id"])
        report = {"ok": not bad and dup_ok, "mode": mode,
                  "probes": facts,
                  "cells_written": len(intended),
                  "verified": len(intended) - len(bad),
                  "mismatches": bad,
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
