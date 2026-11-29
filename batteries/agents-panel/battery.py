#!/usr/bin/env python3
"""Battery for the AGENTS panel generator.

Runs agents_panel.py (generate + push), then checks the produced
agents.json: shape, seat set (the removed seat must not appear),
resource row group (each resource exactly once, kind-marked),
non-negative numbers, null placement per the honesty rules,
generated_at freshness, and the push round-trip hash read back
through the ymfm SSH door.

Tasks counters (2026-11-28): every row must carry an integer "tasks"
(no nulls anywhere — every row's executions are logged somewhere),
state.json must hold the tasks block with a named source per row,
Logan's count must equal his meter-ledger rows, and unit checks on
the imported module prove the seeds apply exactly once, synthetic
deltas increment, and bus records never double-count.
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HOME = os.path.expanduser("~")
HERE = os.path.join(HOME, "workspace", "toolshop", "agents-panel")
LOCAL_OUT = os.path.join(HOME, "workspace", "agent-system-notes", "imperatives", "agents.json")
SSH = os.path.join(HOME, "workspace", "agent-system-notes", "fleet", "ymfm", "ymfm-ssh.sh")
REMOTE_PATH = "/mnt/c/Users/cesco/bus/agents.json"
STATE_FILE = os.path.join(HERE, "state.json")
LOGAN_LEDGER = os.path.join(HOME, "workspace", "toolshop", "logan-meter",
                            "usage-ledger.jsonl")
EXPECTED_SEATS = ["Phoenix", "Rex", "Grok", "Groq", "Cami", "Nova", "Logan"]
EXPECTED_RESOURCES = ["OBSIDIAN", "SAGE", "DART", "ATLAS", "FORGE", "FLARE"]
FREE_NULL_OK = {"Phoenix", "Rex"}          # threads not observable / not capped
CAP_NULL_OK = {"Groq", "Cami", "Nova", "Logan"}  # UNMETERED in AGENT-REPORT
VALID_STATES = {"WORKING", "IDLE", "QUEUED", "BLOCKED", "OFFLINE",
                "UNKNOWN"}  # UNKNOWN: agents-live builder's honest no-log state (Nova)

results = []


def check(label, ok, detail=""):
    results.append((label, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f" — {detail}" if detail else ""))


def main():
    gen = subprocess.run([sys.executable, os.path.join(HERE, "agents_panel.py")],
                         capture_output=True, text=True, timeout=600)
    check("generator runs and self-verifies push", gen.returncode == 0,
          gen.stdout.strip().splitlines()[-1] if gen.stdout.strip() else gen.stderr[:200])

    try:
        doc = json.load(open(LOCAL_OUT, encoding="utf-8"))
    except (OSError, ValueError) as exc:
        check("agents.json parses", False, str(exc))
        return summarize()
    check("agents.json parses", True)
    check("top-level shape {generated_at, rows}",
          set(doc.keys()) == {"generated_at", "rows"} and isinstance(doc["rows"], list))

    gen_ts = None
    try:
        gen_ts = datetime.fromisoformat(doc["generated_at"])
    except (ValueError, TypeError, KeyError):
        pass
    check("generated_at parses", gen_ts is not None)
    if gen_ts is not None:
        age = (datetime.now(timezone.utc) - gen_ts.astimezone(timezone.utc)).total_seconds()
        check("generated_at fresh (<300s old)", -60 <= age < 300, f"age {age:.0f}s")

    names = [r.get("name") for r in doc["rows"]]
    seat_names = [r.get("name") for r in doc["rows"] if r.get("kind") == "seat"]
    res_names = [r.get("name") for r in doc["rows"] if r.get("kind") == "resource"]
    check("every expected seat present exactly once",
          sorted(seat_names) == sorted(EXPECTED_SEATS)
          and len(seat_names) == len(set(seat_names)),
          f"seat rows: {seat_names}")
    check("every expected resource present exactly once",
          sorted(res_names) == sorted(EXPECTED_RESOURCES)
          and len(res_names) == len(set(res_names)),
          f"resource rows: {res_names}")
    check("removed seat appears nowhere in agents.json", "Kimi" not in names,
          f"rows: {names}")

    shape_ok, neg_ok, null_ok, state_ok = True, True, True, True
    tasks_ok = True
    _base_keys = {"name", "kind", "free", "live", "cap_pct", "done_hr",
                  "state", "tasks", "resource"}
    _extra_keys = {"source", "counts_note", "last_activity", "last_work",
                   "counts_60m", "counts_today", "commits", "runs",
                   "last_run_status"}  # provenance fields (live merge, FORGE, carried pen counts)
    for r in doc["rows"]:
        if not _base_keys <= set(r.keys()) <= _base_keys | _extra_keys:
            shape_ok = False
        if not isinstance(r.get("tasks"), int) or r["tasks"] < 0:
            tasks_ok = False
        for field in ("free", "live", "cap_pct", "done_hr"):
            val = r.get(field)
            if isinstance(val, (int, float)) and val < 0:
                neg_ok = False
        if r.get("kind") == "resource":
            # Resources carry no capacity %; done_hr is a real integer
            # from the bus disposition records (GITHUB: 0 from its
            # Actions history). free is null only for UBUNTU and
            # CLOUDFLARE (neither has a thread/slot pool on record).
            if r.get("cap_pct") is not None or not isinstance(r.get("done_hr"), int):
                null_ok = False
            if r.get("free") is None and r["name"] not in ("OBSIDIAN", "FLARE"):
                null_ok = False
            if r.get("live") is None or r.get("state") is None:
                null_ok = False
        else:
            if r.get("free") is None and r["name"] not in FREE_NULL_OK:
                null_ok = False
            if r.get("cap_pct") is None and r["name"] not in CAP_NULL_OK:
                null_ok = False
            if r.get("live") is None or r.get("done_hr") is None or r.get("state") is None:
                null_ok = False
        if r.get("state") not in VALID_STATES:
            state_ok = False
    check("row shape {name, kind, free, live, cap_pct, done_hr, state, tasks, resource}", shape_ok)
    _want_resource = {"Phoenix": "Muse", "Rex": "Claude Code",
                      "Grok": "xAI Grok", "Groq": "Groq", "Cami": "Gemini",
                      "Nova": "MS 365 Copilot", "Logan": "GitHub Copilot",
                      "OBSIDIAN": "Ubuntu WSL2", "SAGE": "Qwen 2.5 7B",
                      "DART": "Llama 3.2 3B", "ATLAS": "Nomic Embed",
                      "FORGE": "GitHub", "FLARE": "Cloudflare"}
    check("resource field == pre-alias identity map (Robb 2026-11-28)",
          all(r.get("resource") == _want_resource.get(r["name"]) for r in doc["rows"]),
          str({r["name"]: r.get("resource") for r in doc["rows"]}))
    check("no numeric field negative", neg_ok)
    check("nulls only where the honesty rules allow", null_ok)
    check("states are display states (WORKING/IDLE/QUEUED/BLOCKED/OFFLINE)", state_ok)
    check("states are truthful vs the row's own numbers (Robb 2026-11-28)",
          all((r["live"] > 0) == (r["state"] == "WORKING")
              for r in doc["rows"] if r["state"] != "BLOCKED")
          and all(r["live"] == 0 for r in doc["rows"] if r["state"] == "BLOCKED"),
          str({r["name"]: (r["state"], r["live"]) for r in doc["rows"]}))
    check("tasks is a non-negative integer on every row (no nulls)", tasks_ok)
    github_row = next(r for r in doc["rows"] if r["name"] == "FORGE")
    check("resource done_hr integers from their sources; FORGE carries real GitHub numbers",
          all(isinstance(r["done_hr"], int) and r["done_hr"] >= 0
              for r in doc["rows"] if r["kind"] == "resource")
          and github_row["tasks"] >= 1
          and isinstance(github_row.get("commits"), int)
          and github_row["commits"] >= 4,
          f"FORGE tasks {github_row['tasks']}, commits {github_row.get('commits')}")

    by_name = {r["name"]: r for r in doc["rows"]}
    check("seeded counters at or past their seeds (Rex >= 14, Grok >= 5)",
          by_name["Rex"]["tasks"] >= 14 and by_name["Grok"]["tasks"] >= 5,
          f"Rex {by_name['Rex']['tasks']}, Grok {by_name['Grok']['tasks']}")
    check("audit wiring: API-seat counters include tonight's audit-log work "
          "(Grok >= 20 = 5 seed + 6 loop + 9 crank, Groq >= 11, Cami >= 61)",
          by_name["Grok"]["tasks"] >= 20 and by_name["Groq"]["tasks"] >= 11
          and by_name["Cami"]["tasks"] >= 61,
          f"Grok {by_name['Grok']['tasks']}, Groq {by_name['Groq']['tasks']}, "
          f"Cami {by_name['Cami']['tasks']}")

    try:
        ledger_rows = sum(1 for ln in open(LOGAN_LEDGER, encoding="utf-8")
                          if ln.strip())
    except OSError:
        ledger_rows = 0
    check("Logan tasks equals his meter-ledger item rows",
          by_name["Logan"]["tasks"] == ledger_rows,
          f"panel {by_name['Logan']['tasks']} vs ledger {ledger_rows}")

    try:
        state = json.load(open(STATE_FILE, encoding="utf-8"))
        tstate = state.get("tasks", {})
        sources = tstate.get("sources", {})
        # State keys are internal (QWEN/LLAMA/EMBED); panel rows carry
        # the functional display names (SAGE/DART/ATLAS) — translate.
        ROW_COUNT_KEY = {"SAGE": "QWEN", "DART": "LLAMA", "ATLAS": "EMBED",
                         "OBSIDIAN": "UBUNTU", "FORGE": "GITHUB",
                         "FLARE": "CLOUDFLARE"}
        key = lambda n: ROW_COUNT_KEY.get(n, n)
        check("state holds tasks block with a named source per row",
              set(sources) >= {key(n) for n in by_name}
              and all(sources[key(n)] for n in by_name),
              f"sources for {sorted(sources)}")
        check("state counts match the pushed rows",
              all(tstate.get("counts", {}).get(key(n)) == r["tasks"]
                  for n, r in by_name.items()))
    except (OSError, ValueError) as exc:
        check("state holds tasks block with a named source per row", False, str(exc))
        check("state counts match the pushed rows", False, str(exc))

    unit_tasks_checks()
    unit_audit_checks()
    unit_merge_live_checks()
    unit_pen_fallback_checks()

    with open(LOCAL_OUT, "rb") as fh:
        local_hash = hashlib.sha256(fh.read()).hexdigest()
    read = subprocess.run([SSH, f"sha256sum {REMOTE_PATH}"],
                          capture_output=True, text=True, timeout=120)
    remote_hash = read.stdout.split()[0] if read.returncode == 0 and read.stdout.split() else ""
    check("push round-trip hash matches (door read-back)",
          remote_hash == local_hash, f"remote {remote_hash[:16]} vs local {local_hash[:16]}")
    return summarize()


def unit_audit_checks():
    """Deterministic checks on the audit-log activity parsers (Robb,
    2026-11-28 22:56): synthetic loop/crank/burst/poker logs with a
    fixed 'now' — totals, trailing-hour completions, and the 15-min
    LIVE window per API seat."""
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "agents_panel", os.path.join(HERE, "agents_panel.py"))
    ap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ap)
    from datetime import datetime as _dt
    now = _dt(2026, 11, 28, 23, 0, tzinfo=ap.CST)
    with tempfile.TemporaryDirectory() as td:
        loop = os.path.join(td, "loop.md")
        with open(loop, "w", encoding="utf-8") as fh:
            fh.write("- 2026-11-28 22:46 CST: pass 1 A — done\n")
            fh.write("- 2026-11-28 22:52 CST: pass 2 B — done\n")
            fh.write("- 2026-11-28 20:00 CST: pass 3 C — old\n")
            fh.write("- 2026-11-28 22:52 CST: LOOP CLOSED — not a pass\n")
        crank = os.path.join(td, "crank.md")
        with open(crank, "w", encoding="utf-8") as fh:
            fh.write("# CRANK LOG — 2026-11-28 22:39-22:44 CST\n\n")
            fh.write("- crank-a.txt — landed. (100 B)\n")
            fh.write("- crank-b.txt — FAILED: provider drop\n")
            fh.write("- crank-c.txt — landed. (100 B)\n")
        burst = os.path.join(td, "burst.md")
        with open(burst, "w", encoding="utf-8") as fh:
            fh.write("# BURST LOG — 2026-11-28 22:33 CST\n\n## Jobs\n")
            fh.write("1. ALPHA JOB\n   - Groq: DONE — verdicts\n")
            fh.write("   - Cami: DONE — verdicts\n")
            fh.write("2. BETA JOB\n   - Groq: NOT ATTEMPTED — stopped\n")
            fh.write("   - Cami: DONE (failover) — verdicts\n")
        # No verdict files in the fixture dir: burst events fall back
        # to the log mtime — pin it old so hr/live math is exact.
        _old = _dt(2026, 11, 28, 20, 30, tzinfo=ap.CST).timestamp()
        os.utime(burst, (_old, _old))
        poker = os.path.join(td, "log.jsonl")
        with open(poker, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": "2026-11-28T22:58:00-06:00",
                                 "seat": "groq", "event": "started",
                                 "packet": "p1"}) + "\n")
            fh.write(json.dumps({"ts": "2026-11-28T22:59:00-06:00",
                                 "seat": "groq", "event": "closing",
                                 "ok": True, "packet": "p1"}) + "\n")
            fh.write(json.dumps({"ts": "2026-11-28T21:00:00-06:00",
                                 "seat": "cami", "event": "closing",
                                 "ok": False, "packet": "p2"}) + "\n")
        act = ap.audit_activity(now, loop_path=loop, crank_path=crank,
                                burst_path=burst, poker_path=poker,
                                audits_dir=td)
    check("unit audit: Grok total = 2 timed passes + 1 old pass + 2 crank outputs",
          act["Grok"]["total"] == 5, str(act["Grok"]))
    check("unit audit: Grok done_hr counts the trailing hour only (2 passes + 2 crank)",
          act["Grok"]["done_hr"] == 4, str(act["Grok"]))
    check("unit audit: Grok live (pass 8 min ago)",
          act["Grok"]["live"] == 1, str(act["Grok"]))
    check("unit audit: Groq total = 1 burst DONE + 1 poker completion; live via poker",
          act["Groq"]["total"] == 2 and act["Groq"]["live"] == 1
          and act["Groq"]["done_hr"] == 1, str(act["Groq"]))
    check("unit audit: Cami total = 2 burst DONE; failed poker closing is not a task; old records are not live",
          act["Cami"]["total"] == 2 and act["Cami"]["done_hr"] == 0
          and act["Cami"]["live"] == 0, str(act["Cami"]))


def unit_merge_live_checks():
    """Deterministic checks on the agents-live merge (2026-11-28
    23:07): fresh file overrides state/live/done_hr/cap_pct and
    attaches provenance; null live values never clobber panel
    counters; tasks is never taken from the live file; FLARE keeps
    its job-based done_hr; a stale file is ignored whole."""
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "agents_panel", os.path.join(HERE, "agents_panel.py"))
    ap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ap)
    from datetime import datetime as _dt
    now = _dt(2026, 11, 28, 23, 10, tzinfo=ap.CST)
    base = [{"name": "Grok", "state": "WORKING", "live": 1,
             "done_hr": 15, "tasks": 20, "cap_pct": None},
            {"name": "FLARE", "state": "WORKING", "live": 1,
             "done_hr": 2, "tasks": 2, "cap_pct": None},
            {"name": "Rex", "state": "IDLE", "live": 0,
             "done_hr": 3, "tasks": 14, "cap_pct": 40.0}]
    live_doc = {"generated_at": "2026-11-28T23:07:01-06:00", "rows": [
        {"name": "Grok", "state": "IDLE", "live": 0, "done_hr": 30,
         "tasks": 30, "cap_pct": 5.4, "last_work": "crank waves",
         "counts_today": 30, "source": "audits/crank-log.md"},
        {"name": "FLARE", "state": "WORKING", "live": 1,
         "done_hr": 5870, "tasks": 5872, "cap_pct": None,
         "counts_60m": 5870, "source": "call-log.jsonl"},
        {"name": "Rex", "state": "WORKING", "live": 1,
         "done_hr": None, "tasks": None, "cap_pct": 42.1,
         "last_work": "backlog grind", "source": "agents.json"}]}
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "agents-live.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(live_doc, fh)
        rows = ap.merge_live([dict(r) for r in base], now, path=p)
        by = {r["name"]: r for r in rows}
        check("unit merge: Grok state/live/done_hr/cap_pct from live, tasks stays panel's",
              by["Grok"]["state"] == "IDLE" and by["Grok"]["live"] == 0
              and by["Grok"]["done_hr"] == 30 and by["Grok"]["tasks"] == 20
              and by["Grok"]["cap_pct"] == 5.4
              and by["Grok"]["counts_today"] == 30, str(by["Grok"]))
        check("unit merge: FLARE keeps job-based done_hr/tasks, gains provenance",
              by["FLARE"]["done_hr"] == 2 and by["FLARE"]["tasks"] == 2
              and by["FLARE"]["counts_60m"] == 5870, str(by["FLARE"]))
        check("unit merge: null live values never clobber (Rex done_hr/tasks stand)",
              by["Rex"]["done_hr"] == 3 and by["Rex"]["tasks"] == 14
              and by["Rex"]["state"] == "WORKING"
              and by["Rex"]["cap_pct"] == 42.1, str(by["Rex"]))
        stale = {"generated_at": "2026-11-28T22:00:00-06:00",
                 "rows": live_doc["rows"]}
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(stale, fh)
        rows2 = ap.merge_live([dict(r) for r in base], now, path=p)
        check("unit merge: stale live file ignored whole",
              rows2 == base, str(rows2))
        rows3 = ap.merge_live([dict(r) for r in base], now,
                              path=os.path.join(td, "missing.json"))
        check("unit merge: missing live file is a no-op", rows3 == base,
              str(rows3))


def unit_tasks_checks():
    """Deterministic checks on the tasks seed/apply logic, run against
    the imported module with synthetic observations (no live state)."""
    spec = importlib.util.spec_from_file_location(
        "agents_panel", os.path.join(HERE, "agents_panel.py"))
    ap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ap)

    base_obs = {"phoenix_committed": 8, "grok_rows": 80, "groq_ok": 9,
                "cami_ok": 57, "logan_rows": 0, "nova_filings": 0,
                "rex_arches": set(ap.REX_SEED_ARCHES), "bus_records": []}
    st = ap.seed_tasks(base_obs)
    counts = ap.apply_tasks(st, base_obs)
    check("unit: seeds apply exactly (seed obs adds nothing)",
          counts == ap.TASKS_SEEDS, f"{counts}")
    counts = ap.apply_tasks(st, base_obs)
    check("unit: re-applying the same obs never double-counts",
          counts == ap.TASKS_SEEDS, f"{counts}")

    delta_obs = dict(base_obs, grok_rows=83, logan_rows=2,
                     rex_arches=set(ap.REX_SEED_ARCHES) | {"000116"})
    counts = ap.apply_tasks(st, delta_obs)
    check("unit: synthetic deltas increment (Grok +3, Logan +2, Rex +1)",
          counts["Grok"] == 8 and counts["Logan"] == 2
          and counts["Rex"] == 15, f"{counts}")
    counts = ap.apply_tasks(st, delta_obs)
    check("unit: the same delta re-applied is a no-op",
          counts["Grok"] == 8 and counts["Logan"] == 2
          and counts["Rex"] == 15, f"{counts}")

    cut = ap.parse_ts(ap.BUS_HARVEST_CUTOFF)
    recs = [
        {"id": "T-OLD", "model": "llama3.2:3b",
         "ts": cut - timedelta(hours=1)},
        {"id": "T-NEW1", "model": "llama3.2:3b",
         "ts": cut + timedelta(minutes=5)},
        {"id": "T-NEW2", "model": "qwen2.5:7b-instruct",
         "ts": cut + timedelta(minutes=6)},
        {"id": "T-NEW3", "model": None,
         "ts": cut + timedelta(minutes=7)},
    ]
    bus_obs = dict(delta_obs, bus_records=recs)
    counts = ap.apply_tasks(st, bus_obs)
    check("unit: bus records past the cutoff count once (UBUNTU +3, "
          "LLAMA +1, QWEN +1, EMBED +0; pre-cutoff ignored)",
          counts["UBUNTU"] == 45 and counts["LLAMA"] == 14
          and counts["QWEN"] == 1 and counts["EMBED"] == 11,
          f"{counts}")
    counts = ap.apply_tasks(st, bus_obs)
    check("unit: the same bus records recounted change nothing",
          counts["UBUNTU"] == 45 and counts["LLAMA"] == 14
          and counts["QWEN"] == 1 and counts["EMBED"] == 11,
          f"{counts}")
    counts = ap.apply_tasks(st, dict(bus_obs, bus_records=None))
    check("unit: an unobservable bus (None) leaves counters untouched",
          counts["UBUNTU"] == 45, f"{counts}")

    now = datetime(2026, 11, 28, 18, 0, tzinfo=timezone.utc)
    hour_recs = [
        {"id": "H1", "model": "llama3.2:3b",
         "ts": now - timedelta(minutes=10)},
        {"id": "H2", "model": None, "ts": now - timedelta(minutes=20)},
        {"id": "H3", "model": "nomic-embed-text",
         "ts": now - timedelta(minutes=90)},
        {"id": "H4", "model": "qwen2.5:7b-instruct",
         "ts": now - timedelta(minutes=5)},
        {"id": "H5", "model": "llama3.2:3b",
         "ts": now + timedelta(minutes=5)},
    ]
    done = ap.bus_done_hr(hour_recs, now)
    check("unit: trailing-hour bus done_hr (UBUNTU all, models by field, "
          "stale and future excluded)",
          done == {"UBUNTU": 3, "QWEN": 1, "LLAMA": 1, "EMBED": 0},
          f"{done}")
    check("unit: bus_done_hr of an unobservable bus is zeros",
          ap.bus_done_hr(None, now) == {"UBUNTU": 0, "QWEN": 0,
                                        "LLAMA": 0, "EMBED": 0})


def unit_pen_fallback_checks():
    """Pen-fetch degradation (2026-11-29): the nested drive-worker
    spawn can be denied by the runtime exec fault (Errno 13) for
    minutes at a time. A failing fetch must fall back to the last
    successful counts persisted in agents-panel-state.json, marked
    carried with their as-of time; a successful fetch must refresh
    the state file. Deterministic: injected fetches, temp state."""
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "agents_panel", os.path.join(HERE, "agents_panel.py"))
    ap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ap)
    from datetime import datetime as _dt
    now = _dt(2026, 11, 29, 0, 45, tzinfo=ap.CST)
    with tempfile.TemporaryDirectory() as td:
        state_path = os.path.join(td, "agents-panel-state.json")
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump({"done_hr": 3,
                       "intake_ts": "2026-11-29T00:44:00-06:00",
                       "rex_arches": ["000072", "000116"],
                       "nova_count": 2,
                       "fetched_at": "2026-11-29T00:40:00-06:00"}, fh)

        def denied(_now):
            raise PermissionError(13, "Permission denied")

        done, age, arches, nova, prov = ap.pen_output(
            now, state_path=state_path, live_fetch=denied)
        check("unit pen: spawn-denied fetch falls back to last-known counts",
              done == 3 and arches == {"000072", "000116"} and nova == 2
              and age is not None and abs(age - 60) < 1,
              f"done {done}, age {age}, nova {nova}")
        check("unit pen: carried counts are provenance-marked with as-of time",
              prov is not None and "carried" in prov
              and "2026-11-29T00:40:00-06:00" in prov
              and "PermissionError" in prov, str(prov))

        def broken(_now):
            raise RuntimeError("drive-worker list failed: boom")

        done2, _, _, _, prov2 = ap.pen_output(
            now, state_path=state_path, live_fetch=broken)
        check("unit pen: nonzero-exit fetch also degrades to carried counts",
              done2 == 3 and prov2 is not None and "carried" in prov2,
              str(prov2))

        def ok_fetch(_now):
            return 5, 30.0, {"000200"}, 1

        done3, age3, arches3, nova3, prov3 = ap.pen_output(
            now, state_path=state_path, live_fetch=ok_fetch)
        saved = json.load(open(state_path, encoding="utf-8"))
        check("unit pen: successful fetch returns fresh counts, no provenance",
              done3 == 5 and age3 == 30.0 and arches3 == {"000200"}
              and nova3 == 1 and prov3 is None,
              f"done {done3}, prov {prov3}")
        check("unit pen: successful fetch refreshes the state file",
              saved["done_hr"] == 5 and saved["rex_arches"] == ["000200"]
              and saved["nova_count"] == 1
              and saved["fetched_at"].startswith("2026-11-29T00:45"),
              str(saved))


def summarize():
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\nBATTERY: {passed}/{len(results)} PASS")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
