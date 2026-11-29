#!/usr/bin/env python3
"""Battery for the imperatives panel generator.

Checks the generated imperatives.json against its sources, re-deriving
expectations independently (own pen-return matcher, own ledger sum, own
state counts), and verifies the ymfm push by read-back sha256.
Run after imperatives_panel.py. Exit 0 = all pass.
"""

import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import imperatives_panel as panel

FAILURES = []
PASSES = []


def check(name, ok, detail=""):
    (PASSES if ok else FAILURES).append(name)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  -- {detail}" if detail and not ok else ""))


def main():
    payload = json.loads(Path(panel.OUT_LOCAL).read_text(encoding="utf-8"))
    state = panel.load_json(panel.STATE1)
    registers = panel.load_json(panel.REGISTERS)
    report = panel.load_json(panel.AGENT_REPORT)
    board = panel.load_json(panel.BOARD)

    # 1. Shape
    check("shape: top-level keys",
          set(payload) >= {"generated_at", "eta_basis", "imperatives", "metrics", "outstanding"}
          and isinstance(payload["imperatives"], list)
          and isinstance(payload["metrics"], dict)
          and isinstance(payload["outstanding"], list))
    check("shape: eta_basis present", payload.get("eta_basis") == panel.ETA_BASIS)
    check("shape: row fields",
          all(set(r) == {"name", "pct", "eta", "start", "eta_note"} for r in payload["imperatives"])
          and all(set(o) == {"item", "owner", "eta", "note", "start"} for o in payload["outstanding"]))

    # 2. Every Sheet1 imperative exactly once, pct == live state.json J
    expected = {}
    for row_id, (name, _pre) in panel.SHEET1_ROWS.items():
        expected[name] = state["rows"][row_id]["J"]
    got = [r["name"] for r in payload["imperatives"]]
    check("imperatives: every Sheet1 row exactly once",
          sorted(got) == sorted(expected) and len(got) == len(set(got)),
          f"got {got}")
    check("imperatives: pct matches state.json J (all rows except measured rows 3/5)",
          all(r["pct"] == expected[r["name"]] for r in payload["imperatives"]
              if r["name"] not in ("Warp on ymfm", "Warp on work")))
    locked_pct = {"Full design / implementation": 0, "Mining register": 70,
                  "Mining continuous": 75, "Verifiable authority": 15}
    check("imperatives: scope-locked pct values (0/70/75/15)",
          all(next(r["pct"] for r in payload["imperatives"] if r["name"] == n) == v
              for n, v in locked_pct.items()))

    # 3. ETA rule (Robb, 2026-11-28 22:13 — every row carries an ETA;
    # measured where a pace exists, labeled plan estimate otherwise;
    # no nulls, no UNMEASURED). Plan rows match PLAN_ESTIMATES exactly;
    # row 3 keeps its measured utilization note + the ETA est suffix;
    # row 5 keeps warp_work's measured triple when the unlock fired,
    # else the trailing-return-pace ETA or the in-session estimate;
    # the pace row (8) is eta_for or the labeled fallback.
    name_to_id = {n: rid for rid, (n, _p) in panel.SHEET1_ROWS.items()}
    eta_ok = True
    for r in payload["imperatives"]:
        rid = name_to_id[r["name"]]
        if rid == "3":
            note = r["eta_note"] or ""
            if r["eta"] != panel.PLAN_ESTIMATES["3"][0] or not (
                    note.startswith("utilization, trailing 15m")
                    or note.startswith("N/A \u2014 heavy queue empty in window")
                    or note.startswith("node probe failed \u2014 stored value shown")) \
                    or not note.endswith(f"ETA est: {panel.PLAN_ESTIMATES['3'][1]}"):
                eta_ok = False
                print(f"   row3 mismatch: eta {r['eta']} note {note!r}")
            continue
        if rid == "5":
            note = r["eta_note"] or ""
            if not r["eta"] or not (
                    note.startswith("measured concurrency")
                    or "ETA at trailing return pace" in note
                    or "ETA est: in-session drain" in note):
                eta_ok = False
                print(f"   row5 mismatch: eta {r['eta']} note {note!r}")
            continue
        if rid in panel.PLAN_ESTIMATES:
            want_eta, basis = panel.PLAN_ESTIMATES[rid]
            want_note = f"ETA est: {basis}"
            if rid == "2":
                want_note = f"ETA est: {basis}"
            if r["eta"] != want_eta or r["eta_note"] != want_note:
                eta_ok = False
                print(f"   eta mismatch {r['name']}: got {r['eta']}/{r['eta_note']} want {want_eta}/{want_note}")
            continue
        pre = dict((n, p) for n, p in panel.SHEET1_ROWS.values())[r["name"]]
        gain = r["pct"] - pre
        want_eta = None if (r["pct"] >= 100 or gain <= 0) else f"~{math.ceil((100 - r['pct']) / gain)}d"
        if want_eta is not None:
            if r["eta"] != want_eta or r["eta_note"] is not None:
                eta_ok = False
                print(f"   eta mismatch {r['name']}: got {r['eta']}/{r['eta_note']} want {want_eta}/None")
        else:
            if r["eta"] != panel.ETA_FALLBACK[0] \
                    or r["eta_note"] != f"ETA est: {panel.ETA_FALLBACK[1]}":
                eta_ok = False
                print(f"   eta mismatch {r['name']}: got {r['eta']}/{r['eta_note']} want fallback")
    check("imperatives: ETA rule (measured pace or labeled estimate on every row)", eta_ok)
    check("imperatives: no eta null, empty, or UNMEASURED anywhere",
          all(r["eta"] and r["eta"] != "UNMEASURED" for r in payload["imperatives"])
          and all("UNMEASURED" not in str(r["eta"]) for r in payload["imperatives"]))
    _days = {name_to_id[r["name"]]: panel.eta_days(r["eta"]) for r in payload["imperatives"]}
    check("imperatives: rollup row 2 ETA == longest component ETA",
          _days.get("2") == max(d for rid, d in _days.items() if rid != "2" and d is not None),
          str(_days))

    # 3b. Starts: imperatives start == Sheet1 H normalized independently
    def norm_h(h):
        if h is None or not str(h).strip():
            return None
        h = str(h).strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", h):
            return h
        from datetime import datetime as _dt
        from zoneinfo import ZoneInfo as _ZI
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M",
                    "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return _dt.strptime(h, fmt).replace(
                    tzinfo=_ZI("America/Chicago")).isoformat(timespec="seconds")
            except ValueError:
                continue
        return None

    check("imperatives: start present on every row and == normalized H",
          all(r["start"] is not None for r in payload["imperatives"])
          and all(r["start"] == norm_h(state["rows"][name_to_id[r["name"]]].get("H"))
                  for r in payload["imperatives"]),
          str([(r["name"], r["start"]) for r in payload["imperatives"]]))

    # 3c. Warp on ymfm (Grok G1, 2026-11-28): unit fixtures for the
    # interval math, then the live row against an independent
    # 1-second-sampling recomputation from the raw probe data.
    T = 2_000_000.0
    H2 = {"FEED2-0001-SUM7B", "FEED2-0002-SUM7B"}

    def E(ts, pkg, what):
        return (ts, pkg, what)

    P1, P2 = "FEED2-0001-SUM7B", "FEED2-0002-SUM7B"
    fx_full = panel.compute_utilization(
        [E(T - 900, P1, "picked up from the inbox"),
         E(T - 900, P1, "claimed temp=80 mem_gb=8 load1=0.2 depth=3 heavy_busy=False"),
         E(T, P1, "done temp=80 mem_gb=8 load1=0.2 depth=3 ok=True")], H2, T)
    check("warp fixture: full utilization -> pct 100, run 900/900, no gating",
          fx_full["pct"] == 100 and fx_full["run_s"] == 900
          and fx_full["demanded_s"] == 900 and fx_full["gated_hot"] == 0
          and fx_full["gated_blind"] == 0, str(fx_full))
    fx_half = panel.compute_utilization(
        [E(T - 2000, P2, "picked up from the inbox"),
         E(T - 1999, P2, "disposition defer - admission: free RAM 1.5 GB < 2"),
         E(T - 900, P1, "picked up from the inbox"),
         E(T - 900, P1, "claimed temp=80 mem_gb=8 load1=0.2 depth=3 heavy_busy=False"),
         E(T - 450, P1, "done temp=80 mem_gb=8 load1=0.2 depth=3 ok=True")], H2, T)
    check("warp fixture: one runs half the window, one waits (RAM) -> pct 50, other wait 450",
          fx_half["pct"] == 50 and fx_half["run_s"] == 450
          and fx_half["demanded_s"] == 900 and fx_half["other_wait_s"] == 450,
          str(fx_half))
    fx_empty = panel.compute_utilization([], H2, T)
    check("warp fixture: empty window -> pct null (N/A), demanded 0",
          fx_empty["pct"] is None and fx_empty["demanded_s"] == 0, str(fx_empty))
    fx_hot = panel.compute_utilization(
        [E(T - 2000, P1, "picked up from the inbox"),
         E(T - 1999, P1, "disposition defer - admission: temp 93.1C >= 85")], H2, T)
    check("warp fixture: heat-gated all window -> pct 0, gated_hot 900 excluded from run",
          fx_hot["pct"] == 0 and fx_hot["run_s"] == 0
          and fx_hot["demanded_s"] == 900 and fx_hot["gated_hot"] == 900
          and fx_hot["gated_blind"] == 0, str(fx_hot))
    fx_blind = panel.compute_utilization(
        [E(T - 2000, P1, "picked up from the inbox"),
         E(T - 1999, P1, "disposition hold - admission: vitals stale")], H2, T)
    check("warp fixture: vitals-stale all window -> gated_blind 900",
          fx_blind["pct"] == 0 and fx_blind["gated_blind"] == 900
          and fx_blind["gated_hot"] == 0, str(fx_blind))
    fx_mix = panel.compute_utilization(
        [E(T - 900, P1, "picked up from the inbox"),
         E(T - 900, P1, "disposition defer - admission: temp 93.1C >= 85"),
         E(T - 600, P1, "picked up from the inbox"),
         E(T - 600, P1, "claimed temp=80 mem_gb=8 load1=0.2 depth=3 heavy_busy=False"),
         E(T, P1, "done temp=80 mem_gb=8 load1=0.2 depth=3 ok=True")], H2, T)
    check("warp fixture: gated 300s then runs 600s -> pct 67, gated_hot 300",
          fx_mix["pct"] == 67 and fx_mix["run_s"] == 600
          and fx_mix["gated_hot"] == 300 and fx_mix["demanded_s"] == 900,
          str(fx_mix))

    row3 = next(r for r in payload["imperatives"] if r["name"] == "Warp on ymfm")
    probe = panel._ymfm_probe_data()
    if probe is None:
        check("warp live: probe failed -> stored pct + fallback note",
              row3["pct"] == state["rows"]["3"]["J"]
              and (row3["eta_note"] or "").startswith("node probe failed \u2014 stored value shown")
              and row3["eta"] == panel.PLAN_ESTIMATES["3"][0],
              f"row3 {row3}")
    else:
        evs = [(float(ts), str(p), str(w)) for ts, p, w in probe.get("events", [])]
        models = probe.get("models") or {}
        cand = {p for _t, p, _w in evs} | set(probe.get("inbox") or [])
        heavy = set()
        for p in cand:
            mdl = models.get(p)
            if mdl:
                if str(mdl).startswith("qwen2.5:7b"):
                    heavy.add(p)
            elif p.rsplit("-", 1)[-1] == "SUM7B":
                heavy.add(p)
        # Recompute the payload's own window: it ends at the probe
        # time inside the generator, which build_payload keeps within
        # seconds of generated_at. (Using the battery's own probe
        # time here would race live node state between the two runs.)
        from datetime import datetime as _dt2
        t_end = _dt2.fromisoformat(payload["generated_at"]).timestamp()
        w0 = t_end - panel.UTIL_WINDOW_S
        by_pkg = {}
        for ts, p, w in evs:
            if p in heavy:
                by_pkg.setdefault(p, []).append((ts, w))
        gate_evs = sorted((ts, panel.classify_gate(w)) for lst in by_pkg.values()
                          for ts, w in lst
                          if w.startswith(("disposition defer", "disposition hold")))
        s_run = s_dem = s_hot = s_blind = 0
        for sec in range(int(w0), int(t_end)):
            t = sec + 0.5
            running = waiting = False
            for lst in by_pkg.values():
                st = "absent"
                attempt = False
                for ts, w in sorted(lst, key=lambda e: e[0]):
                    if ts > t:
                        break
                    if w.startswith("picked up"):
                        if st == "absent":
                            st = "wait"
                        attempt = True
                    elif w.startswith(("disposition defer", "disposition hold")):
                        attempt = False
                    elif w.startswith(("done", "finished", "set aside",
                                        "disposition question",
                                        "stale heavy lock cleared")):
                        attempt = False
                        st = "absent"
                if st == "wait":
                    waiting = True
                    if attempt:
                        running = True
            if not waiting:
                continue
            s_dem += 1
            if running:
                s_run += 1
                continue
            reason = "other"
            for ts, r in gate_evs:
                if ts <= t:
                    reason = r
                else:
                    break
            if reason == "hot":
                s_hot += 1
            elif reason == "blind":
                s_blind += 1
        if s_dem == 0:
            check("warp live: sampling finds no demand -> row pct null with N/A note",
                  row3["pct"] is None
                  and (row3["eta_note"] or "").startswith("N/A \u2014 heavy queue empty in window"),
                  f"row3 {row3}")
        else:
            s_pct = int(100.0 * s_run / s_dem + 0.5)
            note = row3["eta_note"] or ""
            m_hot = re.search(r"gated hot (\d+)s", note)
            m_blind = re.search(r"gated blind (\d+)s", note)
            check("warp live: row pct == independent sampling recomputation (±1)",
                  row3["pct"] is not None and abs(row3["pct"] - s_pct) <= 1,
                  f"row {row3['pct']} sampled {s_pct} (run {s_run}/dem {s_dem})")
            check("warp live: gated split present in note and matches sampling (±10s)",
                  m_hot is not None and m_blind is not None
                  and abs(int(m_hot.group(1)) - s_hot) <= 10
                  and abs(int(m_blind.group(1)) - s_blind) <= 10,
                  f"note {note!r} sampled hot {s_hot} blind {s_blind}")

    # 3d. Warp on work (Grok G1, 2026-11-28): warp_work fixtures —
    # no log -> (0, None, UNMEASURED); one executor, no overlap -> 0;
    # two executors overlapping with >= 10 returns -> pct > 0 and the
    # ETA unlock fires. Live row: pct/note equal a fresh warp_work
    # call at the payload's generated_at with the same pending count.
    import tempfile as _tf
    import os as _os
    from datetime import datetime as _dt3, timedelta as _td3
    _now = _dt3.now(panel.CST)
    p0 = panel.warp_work(_now, pending_count=5, log_path="/nonexistent/headless.jsonl")
    check("warp-work fixture: no log -> 0, eta null, UNMEASURED",
          p0[0] == 0 and p0[1] is None and p0[2].startswith("UNMEASURED"), str(p0))
    _base = _now - _td3(hours=2)

    def _evlog(recs):
        f = _tf.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
        for r in recs:
            f.write(json.dumps(r) + "\n")
        f.close()
        return f.name

    _one = [{"ts": _base.isoformat(), "executor": "A", "kind": "claim"}] + [
        {"ts": (_base + _td3(minutes=m)).isoformat(), "executor": "A", "kind": "heartbeat"}
        for m in range(120)]
    _p1 = _evlog(_one)
    try:
        p1 = panel.warp_work(_now, pending_count=5, log_path=_p1)
    finally:
        _os.unlink(_p1)
    check("warp-work fixture: single executor, no overlap -> 0",
          p1[0] == 0 and p1[1] is None, str(p1))
    _two = list(_one)
    _two += [{"ts": _base.isoformat(), "executor": "B", "kind": "claim"}] + [
        {"ts": (_base + _td3(minutes=m)).isoformat(), "executor": "B", "kind": "heartbeat"}
        for m in range(120)]
    for i in range(12):
        _two.append({"ts": (_base + _td3(minutes=10 + i)).isoformat(),
                     "executor": "A", "kind": "terminal", "ok": True})
        _two.append({"ts": (_base + _td3(minutes=10 + i)).isoformat(),
                     "executor": "A", "kind": "claim"})
    _p2 = _evlog(_two)
    try:
        p2 = panel.warp_work(_now, pending_count=36, log_path=_p2)
    finally:
        _os.unlink(_p2)
    check("warp-work fixture: two executors + 12 returns -> pct > 0, ETA unlocked",
          p2[0] > 0 and p2[1] is not None and p2[1].startswith("~"), str(p2))
    row5 = next(r for r in payload["imperatives"] if r["name"] == "Warp on work")
    _gen = _dt3.fromisoformat(payload["generated_at"])
    p_live = panel.warp_work(_gen, pending_count=payload["metrics"]["pen_rows_open"])
    if p_live[1] is not None:
        _row5_ok = (row5["pct"] == p_live[0] and row5["eta"] == p_live[1]
                    and row5["eta_note"] == p_live[2])
    else:
        # Display override (Robb 2026-11-28 22:13): the measured %
        # stands and the note keeps warp_work's text; the ETA is the
        # trailing-return pace or the labeled in-session estimate.
        _row5_ok = (row5["pct"] == p_live[0] and bool(row5["eta"])
                    and (row5["eta_note"] or "").startswith(p_live[2]))
    check("warp-work live: row 5 pct == fresh warp_work; ETA measured or labeled override",
          _row5_ok, f"row {row5} recomputed {p_live}")

    # 4. Outstanding: owners are roster names (+ Robb), all eta null, named items present.
    # Panel-gap extension (2026-11-28): graph rows take the executor's
    # mapped owner or its capitalized raw label, and the bus row is owned
    # by OBSIDIAN (the agents-panel display name for the node) -- the
    # allowed set is roster + Robb + OBSIDIAN + graph executor labels.
    import json as _json
    graph_open = []
    for ln in Path(panel.WORK_GRAPH).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            rec = _json.loads(ln)
        except ValueError:
            continue
        if rec.get("type") == "task" and rec.get("status") in ("ready", "in-flight", "claimed"):
            graph_open.append(rec)
    graph_owner_labels = set(panel.EXECUTOR_OWNER.values()) | {
        str(t.get("executor") or "").capitalize() for t in graph_open}
    roster = {row[0] for row in registers["sheet2"]["rows"]} | {"Robb", "OBSIDIAN"} | graph_owner_labels
    check("outstanding: owners are roster names (+ Robb / OBSIDIAN / graph executor labels)",
          all(o["owner"] in roster for o in payload["outstanding"]),
          str([o for o in payload["outstanding"] if o["owner"] not in roster]))
    check("outstanding: every eta present and well-formed (Robb 2026-11-28 22:13)",
          all(o["eta"] and re.fullmatch(r"~\d+d( est)?", str(o["eta"]))
              for o in payload["outstanding"]),
          str([o for o in payload["outstanding"] if not o["eta"]]))
    items = [o["item"] for o in payload["outstanding"]]
    # Grouped OUTSTANDING (2026-11-28 19:14): per-owner top-5 with a
    # count header. The ARCH-000114 gate row sits deep in Rex's queue
    # and is capped out of the top 5 by design; its existence in the
    # queue is guarded arithmetically by the Rex header-total check in
    # section 5d (pen + graph-cli + gate).
    check("outstanding: blocked-seat enabling item present (Logan)",
          any("Logan" in i for i in items))
    check("outstanding: removed seat generates no outstanding item",
          not any("Kimi" in o["item"] or "Kimi" in o["note"]
                  for o in payload["outstanding"]),
          str([o for o in payload["outstanding"] if "Kimi" in o["item"]]))
    check("outstanding: blocked-seat items owned by Phoenix",
          all(o["owner"] == "Phoenix" for o in payload["outstanding"] if "seat blocked" in o["item"]))
    check("outstanding: NTFY item present, owner Robb",
          any("NTFY" in o["item"] and o["owner"] == "Robb" for o in payload["outstanding"]))

    # 5. Pen outstanding re-derived independently from fresh listings
    input_names, output_names = panel.pen_listings()
    returned = set()
    for n in output_names:
        m = re.match(r"ARCH-(\d{6})-(RESULT|RETURN-BUNDLE)", n)
        if m:
            returned.add(m.group(1))
    want_pending = set()
    for n in input_names:
        m = re.match(r"ARCH-(\d{6})", n)
        if m:
            if m.group(1) not in returned:
                want_pending.add(n)
        elif not any(n in o for o in output_names):
            want_pending.add(n)
    got_pending = {o["item"] for o in payload["outstanding"] if o["owner"] == "Rex"
                   and o["note"].startswith("return pending")}
    # Grouped: Rex ships only his oldest 5 pen rows; the rest of the
    # pen set is represented by the Rex count header (section 5d).
    _in_files, _ = panel.pen_files()
    _mod = {f["Name"]: f.get("ModTime") for f in _in_files}
    want_oldest5 = set(sorted(want_pending,
                              key=lambda n: panel.modtime_to_start(_mod.get(n)) or "")[:5])
    check("outstanding: pen rows shipped are the oldest 5 of the re-derived set",
          got_pending == want_oldest5 and got_pending <= want_pending,
          f"missing {sorted(want_oldest5 - got_pending)} extra {sorted(got_pending - want_oldest5)}")
    check("outstanding: pen items note names the ETA basis (pace or estimate)",
          all(o["note"] in (
              "return pending \u2014 ETA at trailing return pace (returns in trailing 24h)",
              "return pending \u2014 ETA est: in-session drain at current tempo")
              for o in payload["outstanding"] if o["note"].startswith("return pending")))

    # 5b. Outstanding starts: pen rows == listing ModTime (CST ISO),
    # gate item == ARCH-000113 filing time, fixed items == ruling dates.
    from datetime import datetime as _dt
    from zoneinfo import ZoneInfo as _ZI

    def mod_start(mod):
        if not mod:
            return None
        try:
            return _dt.fromisoformat(str(mod).replace("Z", "+00:00")).astimezone(
                _ZI("America/Chicago")).isoformat(timespec="seconds")
        except ValueError:
            return None

    in_files, _out_files = panel.pen_files()
    mod_by_name = {f["Name"]: f.get("ModTime") for f in in_files}
    check("outstanding: pen starts == listing ModTime",
          all(o["start"] == mod_start(mod_by_name.get(o["item"]))
              for o in payload["outstanding"] if o["note"].startswith("return pending")),
          str([(o["item"], o["start"]) for o in payload["outstanding"]
               if o["note"].startswith("return pending")][:3]))
    gate113 = next((n for n in mod_by_name if n.startswith("ARCH-000113")), None)
    check("outstanding: ARCH-000114 gate start == ARCH-000113 filing time",
          all(o["start"] == mod_start(mod_by_name.get(gate113))
              for o in payload["outstanding"]
              if "ARCH-000114" in o["item"] and "gated on" in o["note"]),
          f"113 file: {gate113}")
    check("outstanding: Logan start == 2026-11-27, NTFY start == 2026-11-28",
          all(o["start"] == "2026-11-27" for o in payload["outstanding"] if "Logan" in o["item"])
          and all(o["start"] == "2026-11-28" for o in payload["outstanding"] if "NTFY" in o["item"]))
    check("outstanding: start present or null-with-reason (note non-empty)",
          all(o["start"] is not None or bool(o["note"].strip())
              for o in payload["outstanding"]))

    # 5c. Panel-gap sources (2026-11-28): work-graph rows re-derived
    # independently (own subject-position DONE matcher over the pool
    # log), courier in-flight, bus backlog row shape.
    done_re = re.compile(
        r"^\s*-?\s*(?:\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?\s*(?:CST|CDT)?:\s*)?"
        r"([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+)\s*(?:\|\s*DONE\s*\||\s+DONE\b)")
    pool_done_ids = set()
    for ln in Path(panel.POOL_LOG).read_text(encoding="utf-8").splitlines():
        mm = done_re.match(ln)
        if mm:
            pool_done_ids.add(mm.group(1))
    want_graph = {}
    for t in graph_open:
        if t["id"] in pool_done_ids:
            continue
        ex = str(t.get("executor") or "")
        want_graph[t["id"]] = panel.EXECUTOR_OWNER.get(ex.lower(), ex.capitalize())
    got_graph = {}
    for o in payload["outstanding"]:
        if o["note"].startswith("work-graph "):
            got_graph[o["item"].split(" - ")[0]] = o["owner"]
    # Grouped: the per-owner cap applies to the owner's MERGED queue
    # (all sources, start ascending, undated last) — so a graph row
    # ships only if it ranks in its owner's merged top 5. Re-derive
    # the merged queues from the sources the battery can date: pen
    # (Rex), graph, the ARCH-000114 gate (Rex), the Logan block
    # (Phoenix), NTFY (Robb). The OBSIDIAN bus row is checked apart.
    _starts = {t["id"]: t.get("ready_since") for t in graph_open}
    _merged = {}
    for n in want_pending:
        _merged.setdefault("Rex", []).append((panel.modtime_to_start(_mod.get(n)), "pen", n))
    _gate_name = next((n for n in input_names if n.startswith("ARCH-000113")), None)
    _merged.setdefault("Rex", []).append(
        (panel.modtime_to_start(_mod.get(_gate_name)) if _gate_name else None,
         "gate", "ARCH-000114"))
    for tid, ow in want_graph.items():
        _merged.setdefault(ow, []).append((_starts.get(tid), "graph", tid))
    _merged.setdefault("Phoenix", []).append((panel.LOGAN_BLOCK_START, "fixed", "Logan"))
    _merged.setdefault("Robb", []).append((panel.NTFY_START, "fixed", "NTFY"))
    want_shipped = {}
    for ow, entries in _merged.items():
        for _st, kind, ident in sorted(
                entries, key=lambda e: (e[0] is None, e[0] or ""))[:5]:
            if kind == "graph":
                want_shipped[ident] = ow
    check("outstanding: work-graph rows shipped are each owner's oldest 5 of the re-derived set",
          got_graph == want_shipped,
          f"missing {sorted(set(want_shipped) - set(got_graph))} "
          f"extra {sorted(set(got_graph) - set(want_shipped))} "
          f"owner-diff {[k for k in want_shipped if k in got_graph and want_shipped[k] != got_graph[k]]}")
    gg = next((t for t in graph_open if t["id"] == "GRAPH-GATE-T1"), None)
    gg_row = next((o for o in payload["outstanding"]
                   if o["item"].startswith("GRAPH-GATE-T1")), None)
    check("outstanding: GRAPH-GATE-T1 (ready, not done) present, owner Phoenix, start == ready_since",
          gg is not None and gg_row is not None
          and gg_row["owner"] == "Phoenix"
          and gg_row["note"] == "work-graph ready"
          and gg_row["start"] == gg.get("ready_since"),
          f"row: {gg_row}")
    done_named = ["CHAOS-T1", "KICKWATCH-T2", "ARCH-000084-T2", "WREFRESH-T1",
                  "GAPLOG-SAN-T1", "YMFM-IND-T1", "WATCHER084-T1", "LOGAN-BURST-T1"]
    check("outstanding: DONE-recorded tasks absent (pool-log completion records)",
          all(not any(o["item"].startswith(tid + " \u2014") for o in payload["outstanding"])
              and tid in pool_done_ids for tid in done_named),
          str([tid for tid in done_named if tid not in pool_done_ids]))
    check("outstanding: courier in-flight on the live log is a true zero",
          panel.courier_outstanding() == []
          and not any(o["note"].startswith("courier packet") for o in payload["outstanding"]))
    import tempfile
    fixture = (
        "2026-11-28T10:00:00-06:00 | GROQ | FOR-GROQ__FIXTURE-OPEN__2026-11-28.txt | SENT | in=0 out=0 | dispatched\n"
        "2026-11-28T10:01:00-06:00 | CAMI | FOR-CAMI__FIXTURE-DONE__2026-11-28.txt | SENT | in=0 out=0 | dispatched\n"
        "2026-11-28T10:02:00-06:00 | CAMI | FOR-CAMI__FIXTURE-DONE__2026-11-28.txt | OK | in=10 out=5 | result written\n"
        "2026-11-28T10:03:00-06:00 | CAMI | FOR-CAMI__FIXTURE-OLD__2026-11-28.txt | OK | in=10 out=5 | result written\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as tf:
        tf.write(fixture)
        fixture_path = Path(tf.name)
    try:
        fx = panel.courier_outstanding(fixture_path)
    finally:
        fixture_path.unlink()
    check("courier fixture: dispatched-not-completed yields exactly the open Groq row",
          len(fx) == 1 and fx[0]["owner"] == "Groq"
          and fx[0]["item"] == "FOR-GROQ__FIXTURE-OPEN__2026-11-28.txt"
          and fx[0]["start"] == "2026-11-28T10:00:00-06:00"
          and fx[0]["eta"] == "~1d est"
          and set(fx[0]) == {"item", "owner", "eta", "note", "start"},
          str(fx))
    bus_rows = [o for o in payload["outstanding"] if o["owner"] == "OBSIDIAN"
                and not o["note"].startswith("group header")]
    check("outstanding: at most one OBSIDIAN bus row, well-formed with a start",
          len(bus_rows) <= 1
          and all(re.fullmatch(r"ymfm bus backlog - \d+ packages queued/in-flight", o["item"])
                  and o["start"] is not None for o in bus_rows),
          str(bus_rows))

    # 5d. Grouping (2026-11-28 19:14): one count header per owner,
    # groups ordered by queue depth descending, <= 5 items per group,
    # and the Rex header total re-derived (pen + graph-cli + gate).
    _rows = payload["outstanding"]
    _headers = [(i, o) for i, o in enumerate(_rows)
                if o["note"].startswith("group header")]
    _depths = []
    _grouping_ok = bool(_headers)
    _seen_owners = []
    for k, (idx, h) in enumerate(_headers):
        mm = re.fullmatch(r"(\d+) queued( - top 5 shown)?", h["item"])
        if not mm:
            _grouping_ok = False
            break
        n = int(mm.group(1))
        _depths.append(n)
        _seen_owners.append(h["owner"])
        end = _headers[k + 1][0] if k + 1 < len(_headers) else len(_rows)
        members = _rows[idx + 1:end]
        if len(members) != min(5, n) or any(m["owner"] != h["owner"] for m in members):
            _grouping_ok = False
    check("outstanding: grouped by owner — one header per owner, <= 5 members each, members match header owner",
          _grouping_ok and len(_seen_owners) == len(set(_seen_owners))
          and _depths == sorted(_depths, reverse=True),
          f"headers {[(h['owner'], h['item']) for _i, h in _headers]}")
    _rex_total = len(want_pending) + sum(1 for ow in want_graph.values() if ow == "Rex") + 1
    _rex_header = next((h["item"] for _i, h in _headers if h["owner"] == "Rex"), None)
    check("outstanding: Rex header total == pen + graph-cli + ARCH-000114 gate (re-derived)",
          _rex_header == f"{_rex_total} queued - top 5 shown",
          f"header {_rex_header!r} derived total {_rex_total}")

    # 6. Metrics re-derived
    m = payload["metrics"]
    check("metrics: seats_working / seats_blocked",
          m["seats_working"] == sum(1 for s in board["seats"] if s.get("state") == "WORKING")
          and m["seats_blocked"] == sum(1 for s in board["seats"] if s.get("state") == "BLOCKED"))
    check("metrics: pen_rows_open == pending count", m["pen_rows_open"] == len(want_pending))
    rex = next(a for a in report["agents"] if a["name"] == "Rex")
    check("metrics: rex_budget_used_pct", m["rex_budget_used_pct"] == rex["used_pct"])
    total = 0.0
    for line in Path(panel.GROK_LEDGER).read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) >= 6:
            mm = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", parts[5])
            if mm:
                total += float(mm.group(1))
    check("metrics: grok spend == ledger sum",
          abs(m["grok_spend_cumulative_usd"] - round(total, 4)) < 1e-9,
          f"json {m['grok_spend_cumulative_usd']} ledger {round(total, 4)}")
    states = {}
    for row in registers["sheet3"]["rows"]:
        states[row[2]] = states.get(row[2], 0) + 1
    check("metrics: sheet3 rows by state", m["sheet3_rows_by_state"] == states)

    # 7. Push round-trip hash
    local_sha = hashlib.sha256(Path(panel.OUT_LOCAL).read_bytes()).hexdigest()
    proc = subprocess.run([str(panel.SSH_DOOR), f"sha256sum {panel.REMOTE_PATH}"],
                          capture_output=True, text=True, timeout=180)
    remote_sha = proc.stdout.split()[0] if proc.stdout.split() else ""
    check("push: remote sha256 == local sha256", remote_sha == local_sha,
          f"local {local_sha} remote {remote_sha}")

    print(f"\nBATTERY: {len(PASSES)} PASS / {len(FAILURES)} FAIL")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
