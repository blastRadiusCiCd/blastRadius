#!/usr/bin/env python3
"""Imperatives panel data generator for the second ymfm dashboard window.

Reads the Imperatives workbook state (Sheet1 %s from the imperatives-sync
state file, Sheet2 roster, Sheet3 build register), the consolidated agent
report, the assignment board, the Grok spend ledger, and the live pen
INPUT/OUTPUT listings; writes imperatives.json phone-side and pushes it
through the ymfm SSH door to the laptop bus, where the watch script
renders it. Push is verified by read-back sha256.

ETA honesty rules (see README.md): an ETA exists only where a measured
pace exists. Pen returns, gated builds, blocked seats and owner-side
checks carry eta = null -- never an invented date. Scope-locked Sheet1
rows (2, 6, 7, 9) also carry eta = null with an eta_note: their % moves
were re-scopes, not pace. Every row carries a start; the watch derives
PEND (time pending) from it at render time.

OUTSTANDING covers every seat's queue, not only the pen (Robb panel-gap
fix, 2026-11-28 18:33): pen filings (Rex), open work-graph tasks (owner
= the task's executor), courier packets dispatched but not completed
(Groq/Cami), and the ymfm bus backlog (OBSIDIAN) all contribute rows in
the same {item, owner, eta, note, start} shape. A seat with no queue
contributes no rows -- a true zero, never a blind spot.
"""

import base64
import hashlib
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HOME = Path.home()
WS = HOME / "workspace"
STATE1 = WS / "toolshop/imperatives-sync/state.json"
REGISTERS = WS / "toolshop/imperatives-sync/registers-state.json"
AGENT_REPORT = WS / "agent-system-notes/imperatives/AGENT-REPORT.json"
BOARD = WS / "agent-system-notes/imperatives/ASSIGNMENT-BOARD.json"
GROK_LEDGER = WS / "agent-system-notes/grok-seat/spend-ledger.tsv"
DRIVE_CLIENT = WS / "agent-system-notes/drive-worker-client.py"
SSH_DOOR = WS / "agent-system-notes/fleet/ymfm/ymfm-ssh.sh"
OUT_LOCAL = WS / "agent-system-notes/imperatives/imperatives.json"
REMOTE_PATH = "/mnt/c/Users/cesco/bus/imperatives.json"

PEN_INPUT_FOLDER = "1pgYpmRxCLQ5fbz1hwjEC1sy3cAM_nNAH"
PEN_OUTPUT_FOLDER = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"

CST = ZoneInfo("America/Chicago")

# Sheet1 rows 2-9: display name + pre-acceleration % (2026-11-28, before
# the PEN-DRAIN-1 acceleration block; recorded in ACCELERATION-WORKLOG.md).
# Current % is read live from state.json column J at every run; the gain
# over the last 24h is current minus pre.
SHEET1_ROWS = {
    "2": ("Full design / implementation", 30),
    "3": ("Warp on ymfm", 50),
    "4": ("Agent reporting", 30),
    "5": ("Warp on work", 45),
    "6": ("Mining register", 25),
    "7": ("Mining continuous", 60),
    "8": ("Messenger tools", 70),
    "9": ("Verifiable authority", 10),
}

ETA_BASIS = "measured = trailing pace - est = plan estimate"

# ETA POLICY (Robb, direct order 2026-11-28 22:13 CST — overrides both
# the scope-lock null ETAs of 17:18 and the G1 UNMEASURED stance):
# every imperative row and every outstanding item carries an ETA.
# Measured where log data supports a pace; otherwise a work-plan
# estimate, rendered "~Nd est" with its basis in the row's note.
# No blank ETAs, no UNMEASURED, anywhere in the payload.
PLAN_ESTIMATES = {
    "2": ("~14d est", "rollup \u2014 last component: Verifiable authority"),
    "3": ("~7d est", "thermal duty cycle \u2014 the heat gate binds at the current package mix"),
    "4": ("~2d est", "remaining seat field wiring at current tempo \u2014 % is a field-fill measure"),
    "6": ("~1d est", "scores verified 9/9 (2026-11-28) \u2014 close-out governance gaps only"),
    "7": ("~4d est", "continuous-mining wiring at current tempo"),
    "9": ("~14d est", "authority chain build + verification (work plan)"),
}
ETA_FALLBACK = ("~2d est", "work-plan tempo")

# Work-graph outstanding rows: plan-estimate ETAs by owner (Robb
# 2026-11-28 22:13). Rex's graph tasks sit behind the pen queue, so
# they carry the drain-scale estimate; phone-side seats turn in ~1d.
GRAPH_ETA = {
    "Phoenix": "~1d est",
    "Checker": "~1d est",
    "Grok": "~1d est",
    "Groq": "~1d est",
    "Cami": "~1d est",
    "Rex": "~3d est",
    "Nova": "~2d est",
}

# Fixed starts for the non-pen outstanding items.
LOGAN_BLOCK_START = "2026-11-27"  # unmetered ruling date
NTFY_START = "2026-11-28"

ARCH_RE = re.compile(r"ARCH-(\d{6})")
RETURN_RE = re.compile(r"^ARCH-(\d{6})-(RESULT|RETURN-BUNDLE)")

# --- Outstanding: every seat's queue (panel-gap fix, 2026-11-28) ---
WORK_GRAPH = WS / "agent-system-notes/backlog/work-graph.jsonl"
POOL_LOG = WS / "agent-system-notes/pool-queue-log.md"
COURIER_LOG = WS / "courier/courier.log"
BUS_INBOX = "/mnt/c/Users/cesco/bus/inbox"
BUS_DOING = "/mnt/c/Users/cesco/bus/doing"

GRAPH_OPEN_STATUSES = {"ready", "in-flight", "claimed"}

# Work-graph executor -> panel owner. "cli" tasks execute in the work
# laptop's CLI slots, which are Rex's sessions (the ARCH-000116/117
# conveyor), so they are Rex's queue. An executor with no mapping keeps
# its raw label, capitalized (e.g. "checker" -> "Checker") -- a task is
# never dropped for an unmapped executor.
EXECUTOR_OWNER = {
    "phoenix": "Phoenix",
    "authoring": "Phoenix",
    "rex": "Rex",
    "cli": "Rex",
    "groq": "Groq",
    "cami": "Cami",
    "grok": "Grok",
    "nova": "Nova",
    "logan": "Logan",
}

# A pool-log completion record puts the task id in subject position --
# at the start of the line, after the optional "- YYYY-MM-DD HH:MM CST:"
# run prefix -- immediately followed by "| DONE |" or " DONE". Run
# summaries that merely enumerate ids mid-sentence are not evidence.
DONE_SUBJECT_RE = re.compile(
    r"^\s*-?\s*(?:\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?\s*(?:CST|CDT)?:\s*)?"
    r"([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+)\s*(?:\|\s*DONE\s*\||\s+DONE\b)")

COURIER_LINE_RE = re.compile(
    r"^(\S+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")
COURIER_DISPATCH_STATUSES = {"SENT", "DISPATCHED", "DISPATCH", "QUEUED", "PENDING"}
COURIER_TERMINAL_STATUSES = {"OK", "ERROR", "DRYRUN", "FAIL", "FAILED"}
COURIER_FOR_RE = re.compile(r"^FOR-([A-Za-z0-9]+)__")

BUS_BACKLOG_PROBE = """
import os, json
out = []
for folder in ("inbox", "doing"):
    base = "/mnt/c/Users/cesco/bus/" + folder
    if not os.path.isdir(base):
        continue
    for name in sorted(os.listdir(base)):
        p = os.path.join(base, name)
        if os.path.isdir(p):
            out.append({"folder": folder, "name": name,
                        "mtime": os.path.getmtime(p)})
print(json.dumps(out))
"""


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def eta_for(pct, gain):
    """Estimated days to 100% at the last-24h pace, or None."""
    if pct >= 100 or gain <= 0:
        return None
    days = math.ceil((100 - pct) / gain)
    return f"~{days}d"


def eta_days(eta):
    """Parse the day count out of a rendered ETA ("~3d" / "~3d est")."""
    if not eta:
        return None
    m = re.match(r"~(\d+)d", str(eta))
    return int(m.group(1)) if m else None


def pen_return_pace(output_files, now=None):
    """Verified pen returns per day over the trailing 24h, from the
    OUTPUT listing's ModTimes (RESULT / RETURN-BUNDLE items only).
    0.0 when no return landed in the window."""
    now = now or datetime.now(timezone.utc)
    count = 0
    for f in output_files:
        if not RETURN_RE.match(f.get("Name") or ""):
            continue
        mod = f.get("ModTime")
        if not mod:
            continue
        try:
            dt = datetime.fromisoformat(str(mod).replace("Z", "+00:00"))
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if (now - dt).total_seconds() <= 24 * 3600:
            count += 1
    return float(count)


def normalize_h_start(h):
    """Normalize a Sheet1 H value to ISO. Date-only stays date-only;
    a datetime gains the CST offset. None if unparseable/empty."""
    if h is None:
        return None
    h = str(h).strip()
    if not h:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", h):
        return h
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M",
                "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(h, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=CST).isoformat(timespec="seconds")
    return None


def modtime_to_start(mod):
    """Pen listing ModTime (UTC ISO) -> CST ISO start. The listing
    carries no created-time field, so ModTime is the filing time."""
    if not mod:
        return None
    try:
        dt = datetime.fromisoformat(str(mod).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.astimezone(CST).isoformat(timespec="seconds")


# --- Warp on ymfm: demanded heavy-slot utilization (Grok G1, 2026-11-28) ---
#
# pct = 100 * run_s / demanded_s over a trailing 15-minute window,
# reconstructed from the node bus events.log. demanded_s = seconds in
# the window when the heavy queue was non-empty OR a heavy job was
# running; run_s = seconds the heavy lock was held (a heavy job's run
# interval = claim -> its terminal done/finished/set-aside event).
# Heavy = the one-heavy-model class: payload model qwen2.5:7b-*
# (SAGE) when a package declares a model, else the SUM7B name suffix;
# SUM/TRIAGE (llama3.2) and EMBED (nomic) packages are light.
# Demanded-but-not-running seconds are split by the gate that caused
# them: gated_hot (deferred on a temperature reading -- the heat
# gate), gated_blind (deferred with no usable sensor: vitals stale or
# missing), and other wait (RAM/disk refusals, ungated queueing).
# Empty demanded -> pct null (N/A), never 0 or 100.

UTIL_WINDOW_S = 900

YMFM_UTIL_PROBE = r"""
import os, json, re
from datetime import datetime
bus = "/mnt/c/Users/cesco/bus"
def parse_ts(s):
    s = s.strip()
    m = re.match(r"^(.*\.\d{6})\d*(.*)$", s)
    if m:
        s = m.group(1) + m.group(2)
    try:
        return datetime.fromisoformat(s).timestamp()
    except ValueError:
        return None
events = []
raw = open(os.path.join(bus, "events.log"), "rb").read()
text = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8-sig", "replace")
for line in text.splitlines():
    parts = line.split("|", 2)
    if len(parts) != 3:
        continue
    ts = parse_ts(parts[0])
    if ts is None:
        continue
    events.append([ts, parts[1], parts[2]])
def read_pkg(p):
    try:
        b = open(p, "rb").read()
    except OSError:
        return None
    for enc in ("utf-8", "utf-16"):
        try:
            return json.loads(b.decode(enc))
        except Exception:
            continue
    return None
models = {}
for folder in ("inbox", "doing", "outbox", "dead"):
    base = os.path.join(bus, folder)
    if not os.path.isdir(base):
        continue
    for name in sorted(os.listdir(base)):
        pj = os.path.join(base, name, "package.json")
        if not os.path.exists(pj):
            continue
        d = read_pkg(pj)
        if not isinstance(d, dict):
            continue
        pl = d.get("payload")
        if isinstance(pl, str):
            try:
                pl = json.loads(pl)
            except Exception:
                pl = None
        if isinstance(pl, dict) and pl.get("model"):
            models[name] = pl["model"]
inbox = []
ibase = os.path.join(bus, "inbox")
if os.path.isdir(ibase):
    inbox = sorted(n for n in os.listdir(ibase)
                   if os.path.isdir(os.path.join(ibase, n)))
import time
print(json.dumps({"now": time.time(), "events": events,
                  "models": models, "inbox": inbox}))
"""

TERMINAL_PREFIXES = ("done", "finished", "set aside")


def classify_gate(what):
    """Gate class for a disposition text: 'blind' when the deferral
    had no usable temperature sensor (vitals stale / file missing),
    'hot' when a temperature reading drove it (the heat gate),
    'lock' for heavy-lock contention, else 'other' (RAM/disk)."""
    if "vitals stale" in what or "vitals file missing" in what:
        return "blind"
    if "temp" in what:
        return "hot"
    if "heavy lock" in what:
        return "lock"
    return "other"


def compute_utilization(events, heavy_ids, t_end, window_s=UTIL_WINDOW_S):
    """Demanded heavy-slot utilization from bus events.

    events: iterable of (ts_epoch, pkg, what) covering the full log
    (state at the window start is carried in from earlier events).
    Returns {pct, run_s, demanded_s, gated_hot, gated_blind,
    other_wait_s, window_s}; pct is None when demanded_s == 0.

    Per heavy package, an episode runs from its first 'picked up'
    until a terminal event (done / finished / set aside). Inside an
    episode the package is demanded throughout (waiting in the inbox,
    including admission backoff, or running); a run interval spans
    claim -> terminal when no disposition intervenes. Waiting seconds
    are attributed to the most recent heavy disposition's gate class
    (the claim loop is serial: the last refusal is the operative one);
    waiting before any disposition is ungated 'other'.
    """
    t0 = t_end - window_s
    by_pkg = {}
    gate_events = []
    for ts, pkg, what in events:
        if pkg not in heavy_ids:
            continue
        by_pkg.setdefault(pkg, []).append((float(ts), what))
        if what.startswith(("disposition defer", "disposition hold")):
            gate_events.append((float(ts), classify_gate(what)))
    gate_events.sort()
    gate_ts = [g[0] for g in gate_events]

    import bisect
    INF = float("inf")
    waits = []  # (start, end) demanded spans (waiting + running)
    runs = []   # (start, end) heavy-lock-held spans
    for pkg, evs in by_pkg.items():
        evs.sort(key=lambda e: e[0])  # stable: log order breaks ts ties
        state = "absent"
        since = None
        attempt = None
        for ts, what in evs:
            if what.startswith("picked up"):
                if state == "absent":
                    state, since = "wait", ts
                if attempt is None:
                    attempt = ts
            elif what.startswith("claimed"):
                if attempt is not None:
                    attempt = ts
            elif what.startswith(("disposition defer", "disposition hold")):
                attempt = None  # refused: still waiting, not running
            elif what.startswith(("disposition question", "stale heavy lock cleared")):
                # Parked on a question, or the lock was reaped after a
                # crashed run: the run (if any) ends here and the
                # package leaves the demanded queue.
                if attempt is not None:
                    runs.append((attempt, ts))
                    attempt = None
                if state == "wait":
                    waits.append((since, ts))
                    state = "absent"
            elif what.startswith(TERMINAL_PREFIXES):
                if attempt is not None:
                    runs.append((attempt, ts))
                    attempt = None
                if state == "wait":
                    waits.append((since, ts))
                    state = "absent"
        if state == "wait":
            waits.append((since, INF))
        if attempt is not None:
            runs.append((attempt, INF))

    bounds = {t0, t_end}
    for a, b in waits + runs:
        for x in (a, b):
            if x != INF and t0 < x < t_end:
                bounds.add(x)
    for ts in gate_ts:
        if t0 < ts < t_end:
            bounds.add(ts)
    pts = sorted(bounds)

    def covered(spans, a, b):
        return any(s <= a and b <= e for s, e in spans)

    run_s = dem_s = hot_s = blind_s = other_s = 0.0
    for a, b in zip(pts, pts[1:]):
        if b <= a:
            continue
        is_run = covered(runs, a, b)
        is_dem = is_run or covered(waits, a, b)
        if not is_dem:
            continue
        dem_s += b - a
        if is_run:
            run_s += b - a
            continue
        i = bisect.bisect_right(gate_ts, a) - 1
        reason = gate_events[i][1] if i >= 0 else "other"
        if reason == "hot":
            hot_s += b - a
        elif reason == "blind":
            blind_s += b - a
        else:
            other_s += b - a
    pct = None
    if dem_s > 0:
        pct = int(math.floor(100.0 * run_s / dem_s + 0.5))
    return {
        "pct": pct,
        "run_s": int(round(run_s)),
        "demanded_s": int(round(dem_s)),
        "gated_hot": int(round(hot_s)),
        "gated_blind": int(round(blind_s)),
        "other_wait_s": int(round(other_s)),
        "window_s": window_s,
    }


def _ymfm_probe_data():
    """Raw node data for the utilization metric (events, declared
    models, current inbox, node clock). None when the door probe
    fails -- callers fall back rather than fabricate."""
    b64 = base64.b64encode(YMFM_UTIL_PROBE.encode("utf-8")).decode("ascii")
    try:
        proc = subprocess.run(
            [str(SSH_DOOR), f"printf %s '{b64}' | base64 -d | python3 -"],
            capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            return None
        data = json.loads(proc.stdout)
    except (subprocess.SubprocessError, OSError, ValueError):
        return None
    if not data.get("now"):
        return None
    return data


def ymfm_utilization(data=None):
    """Row-3 metric from the node probe. Returns the compute dict
    plus 'uncovered' (a heavy package sits in the inbox now but the
    event stream cannot account for its in-window waiting -- flagged,
    never counted), or None when the probe failed."""
    if data is None:
        data = _ymfm_probe_data()
    if data is None:
        return None
    events = [(float(ts), str(pkg), str(what))
              for ts, pkg, what in data.get("events", [])]
    models = data.get("models") or {}
    t_end = float(data["now"])
    candidates = {pkg for _ts, pkg, _w in events} | set(data.get("inbox") or [])
    heavy = set()
    for pkg in candidates:
        model = models.get(pkg)
        if model:
            if str(model).startswith("qwen2.5:7b"):
                heavy.add(pkg)
        elif pkg.rsplit("-", 1)[-1] == "SUM7B":
            heavy.add(pkg)
    result = compute_utilization(events, heavy, t_end)
    t0 = t_end - UTIL_WINDOW_S
    uncovered = False
    for pkg in set(data.get("inbox") or []) & heavy:
        pkg_evs = [(ts, w) for ts, p, w in events if p == pkg]
        if not pkg_evs:
            uncovered = True
            break
        if any(ts >= t0 for ts, _w in pkg_evs):
            continue
        last_what = max(pkg_evs)[1]
        if last_what.startswith(TERMINAL_PREFIXES):
            uncovered = True
            break
    result["uncovered"] = uncovered
    return result


HEADLESS_EVENTS = WS / "agent-system-notes/fleet/work/headless-events.jsonl"
WARP_WORK_TARGET = 4  # FIXED (Grok G1) — a change must show old T, new T,
# the date, and the forcing measurement; never silently retarget.


def warp_work(now, pending_count=None, log_path=HEADLESS_EVENTS):
    """Row-5 metric (Grok G1, 2026-11-28): rolling-24h concurrency of
    headless executors, computed ONLY from a headless-execution event
    log (claim / heartbeat / terminal records, JSONL: {ts, executor,
    kind, waiting_human?, ok?}).

    An executor qualifies at a sample when it holds a live claim, its
    last heartbeat is <= 90s old, it is not waiting on a human, and the
    claim is not an instant-fail (age > 5s). Samples every 30s. If
    overlap seconds (N >= 2) are 0 in the window, pct is 0; else
    pct = 100 * sum(min(N, T)) / (T * samples), T = 4 fixed.
    ETA stays UNMEASURED until the 24h window has overlap > 0 AND
    >= 10 valid returns; then remaining / returns-per-hour.
    Returns (pct, eta, eta_note). No log yet -> (0, None, UNMEASURED
    note): concurrency today is one interactive session, overlap 0."""
    unmeasured = ("UNMEASURED \u2014 no headless overlap measured yet "
                  f"(G1 metric, T={WARP_WORK_TARGET})")
    try:
        lines = Path(log_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0, None, unmeasured + "; no headless event log yet"
    events = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            ts = datetime.fromisoformat(str(rec.get("ts", "")).replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=CST)
        except ValueError:
            continue
        if ts is not None:
            events.append((ts, rec))
    if not events:
        return 0, None, unmeasured + "; headless event log empty"
    events.sort(key=lambda e: e[0])
    window_start = now - timedelta(hours=24)
    step = timedelta(seconds=30)
    samples = 0
    weighted = 0
    overlap_s = 0
    returns_24h = 0
    # Replay: per executor, open claim start + last heartbeat + flags.
    open_claims = {}
    idx = 0
    t = window_start
    while t <= now:
        while idx < len(events) and events[idx][0] <= t:
            ts, rec = events[idx]
            idx += 1
            ex = rec.get("executor")
            if not ex:
                continue
            kind = rec.get("kind")
            if kind == "claim":
                open_claims[ex] = {"since": ts, "hb": ts,
                                   "waiting": bool(rec.get("waiting_human"))}
            elif kind == "heartbeat" and ex in open_claims:
                open_claims[ex]["hb"] = ts
                open_claims[ex]["waiting"] = bool(rec.get("waiting_human"))
            elif kind == "terminal":
                if window_start <= ts and rec.get("ok"):
                    returns_24h += 1
                open_claims.pop(ex, None)
        n = 0
        for c in open_claims.values():
            if (t - c["hb"]).total_seconds() <= 90 and not c["waiting"] \
                    and (t - c["since"]).total_seconds() > 5:
                n += 1
        samples += 1
        weighted += min(n, WARP_WORK_TARGET)
        if n >= 2:
            overlap_s += 30
        t += step
    if overlap_s == 0 or samples == 0:
        return 0, None, unmeasured + "; overlap 0 in trailing 24h"
    pct = round(100 * weighted / (WARP_WORK_TARGET * samples))
    eta = None
    eta_note = (f"measured concurrency (T={WARP_WORK_TARGET}) \u2014 overlap "
                f"{overlap_s}s, {returns_24h} valid returns in 24h; ETA "
                "UNMEASURED until >= 10 valid returns")
    if returns_24h >= 10 and pending_count:
        rph = returns_24h / 24.0
        eta = f"~{math.ceil(pending_count / rph / 24)}d"
        eta_note = (f"measured concurrency (T={WARP_WORK_TARGET}) \u2014 "
                    f"{returns_24h} returns/24h, ETA at that rate")
    return pct, eta, eta_note


def build_imperatives(pending_count=None, returns_per_day=0.0):
    state = load_json(STATE1)
    warp = ymfm_utilization()
    work = warp_work(datetime.now(CST), pending_count)
    rows = []
    for row_id in sorted(SHEET1_ROWS, key=int):
        name, pre = SHEET1_ROWS[row_id]
        pct = state["rows"][row_id]["J"]
        gain = pct - pre
        if row_id == "3":
            # Warp on ymfm is measured, not stored (Grok G1): the %
            # is demanded heavy-slot utilization over the trailing
            # 15 minutes from the node bus events. The note carries
            # the gated split beside the number; the ETA is a labeled
            # plan estimate (Robb 2026-11-28 22:13 — no blank ETAs).
            eta, basis = PLAN_ESTIMATES["3"]
            if warp is None:
                eta_note = "node probe failed \u2014 stored value shown"
            elif warp["pct"] is None:
                pct = None
                eta_note = "N/A \u2014 heavy queue empty in window"
                if warp["uncovered"]:
                    eta_note += " \u00b7 queue beyond event coverage not counted"
            else:
                pct = warp["pct"]
                eta_note = (f"utilization, trailing 15m \u2014 gated hot {warp['gated_hot']}s"
                            f" \u00b7 gated blind {warp['gated_blind']}s")
                if warp["other_wait_s"]:
                    eta_note += f" \u00b7 other wait {warp['other_wait_s']}s"
                if warp["uncovered"]:
                    eta_note += " \u00b7 queue beyond event coverage not counted"
            eta_note += f" \u00b7 ETA est: {basis}"
        elif row_id == "5":
            # Warp on work % is measured, not stored (Grok G1):
            # rolling-24h headless concurrency from the headless
            # event log. Its measured ETA unlock (overlap + >= 10
            # returns) still governs when it fires; until then the
            # ETA is the trailing pen-return pace, or a labeled plan
            # estimate when no return landed in 24h (Robb override
            # 2026-11-28 22:13 — UNMEASURED is retired as a display).
            pct, eta, eta_note = work
            if eta is None or eta == "UNMEASURED":
                if returns_per_day > 0 and pending_count:
                    days = max(1, math.ceil(pending_count / returns_per_day))
                    eta = f"~{days}d"
                    eta_note += " \u00b7 ETA at trailing return pace (returns in trailing 24h)"
                else:
                    eta = "~3d est"
                    eta_note += (" \u00b7 ETA est: in-session drain at current tempo "
                                 "(no returns in trailing 24h)")
        elif row_id == "4":
            # Agent reporting: % is a field-fill measure and stands.
            # ETA is a labeled plan estimate (Robb 2026-11-28 22:13).
            eta, basis = PLAN_ESTIMATES["4"]
            eta_note = f"ETA est: {basis}"
        elif row_id in PLAN_ESTIMATES:
            eta, basis = PLAN_ESTIMATES[row_id]
            eta_note = f"ETA est: {basis}"
        else:
            eta = eta_for(pct, gain)
            eta_note = None
            if eta is None:
                eta, basis = ETA_FALLBACK
                eta_note = f"ETA est: {basis}"
        rows.append({
            "name": name,
            "pct": pct,
            "eta": eta,
            "start": normalize_h_start(state["rows"][row_id].get("H")),
            "eta_note": eta_note,
        })
    return rows


def pen_files():
    def list_folder(folder_id):
        proc = subprocess.run(
            [sys.executable, str(DRIVE_CLIENT), "list", "--folder", folder_id],
            capture_output=True, text=True, timeout=600,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"drive-worker list failed for {folder_id}: {proc.stderr.strip()}")
        data = json.loads(proc.stdout)
        if not data.get("ok"):
            raise RuntimeError(f"drive-worker list not ok for {folder_id}")
        return [f for f in data["files"] if not f.get("IsDir")]

    return list_folder(PEN_INPUT_FOLDER), list_folder(PEN_OUTPUT_FOLDER)


def pen_listings():
    input_files, output_files = pen_files()
    return ([f["Name"] for f in input_files],
            [f["Name"] for f in output_files])


def pen_outstanding(input_names, output_names):
    """INPUT filings with no matching substantive return in OUTPUT.

    A return for an ARCH package is an OUTPUT item named
    ARCH-nnnnnn-RESULT* or ARCH-nnnnnn-RETURN-BUNDLE*. CLASSIFIED
    sidecars and DEFECT notices are intake records, not returns.
    For non-ARCH filings, any OUTPUT item referencing the filing name
    (receipt / defect / result) counts as its return record.
    """
    returned_arch = set()
    for name in output_names:
        m = RETURN_RE.search(name)
        if m:
            returned_arch.add(m.group(1))
    outstanding = []
    for name in input_names:
        m = ARCH_RE.match(name)
        if m:
            if m.group(1) not in returned_arch:
                outstanding.append(name)
        else:
            if not any(name in out_name for out_name in output_names):
                outstanding.append(name)
    return sorted(outstanding)


def grok_spend_total():
    total = 0.0
    with open(GROK_LEDGER, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) < 6:
            continue
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", parts[5])
        if m:
            total += float(m.group(1))
    return round(total, 4)


def pool_done_task_ids():
    """Task ids with a completion record in the pool log.

    The work graph's inline statuses lag reality: finished tasks were
    recorded as DONE evidence lines in pool-queue-log.md, not in the
    graph. A line counts only when the task id sits in subject position
    (DONE_SUBJECT_RE) -- run summaries enumerating ids are not proof.
    """
    done = set()
    try:
        lines = POOL_LOG.read_text(encoding="utf-8").splitlines()
    except OSError:
        return done
    for line in lines:
        m = DONE_SUBJECT_RE.match(line)
        if m:
            done.add(m.group(1))
    return done


def graph_outstanding():
    """Open work-graph tasks (ready / in-flight / claimed) as rows.

    Owner is the task's executor, mapped via EXECUTOR_OWNER; start is
    the task's ready_since (or a claim/queue timestamp) when the record
    carries one, else null. Tasks with a pool-log completion record are
    excluded even though their inline graph status still reads open.
    """
    if not WORK_GRAPH.exists():
        return []
    done_ids = pool_done_task_ids()
    rows = []
    seen = set()
    for line in WORK_GRAPH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("type") != "task":
            continue
        status = rec.get("status")
        if status not in GRAPH_OPEN_STATUSES:
            continue
        tid = rec.get("id")
        if not tid or tid in seen or tid in done_ids:
            continue
        seen.add(tid)
        executor = str(rec.get("executor") or "").strip()
        owner = EXECUTOR_OWNER.get(executor.lower(),
                                   executor.capitalize() if executor else "Unassigned")
        title = str(rec.get("title") or "").strip()
        if len(title) > 68:
            cut = title[:65].rsplit(" ", 1)[0]
            title = (cut if cut else title[:65]) + "..."
        start = (rec.get("ready_since") or rec.get("claimed_at")
                 or rec.get("queued_at") or None)
        rows.append({
            "item": f"{tid} - {title}" if title else tid,
            "owner": owner,
            "eta": GRAPH_ETA.get(owner, "~2d est"),
            "note": f"work-graph {status}",
            "start": start,
        })
    return rows


def courier_outstanding(log_path=COURIER_LOG):
    """Courier packets dispatched but never completed, as rows.

    courier.log lines are `ts | SEAT | packet | STATUS | ...`. A packet
    is in flight when it has a dispatch-status line (SENT / DISPATCHED /
    QUEUED / PENDING) and no terminal-status line (OK / ERROR / DRYRUN /
    FAIL) under the same packet name. Owner is the seat named in the
    packet's FOR-<SEAT>__ prefix; start is the dispatch timestamp.
    courier.py currently logs only terminal lines, so the live log
    yields zero rows -- a true zero, not a blind spot.
    """
    try:
        lines = Path(log_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    dispatched = {}
    completed = set()
    for line in lines:
        m = COURIER_LINE_RE.match(line)
        if not m:
            continue
        ts, seat, packet, status = (m.group(1), m.group(2).strip(),
                                    m.group(3).strip(), m.group(4).strip().upper())
        if status in COURIER_DISPATCH_STATUSES:
            dispatched.setdefault(packet, (seat, ts))
        elif status in COURIER_TERMINAL_STATUSES:
            completed.add(packet)
    rows = []
    for packet, (seat, ts) in dispatched.items():
        if packet in completed:
            continue
        fm = COURIER_FOR_RE.match(packet)
        owner = (fm.group(1) if fm else seat).capitalize()
        rows.append({
            "item": packet,
            "owner": owner,
            "eta": "~1d est",
            "note": "courier packet in flight \u2014 dispatched, no completion in courier.log",
            "start": ts,
        })
    return rows


def bus_backlog():
    """(count, oldest start as CST ISO) for ymfm bus inbox + doing.

    Returns None when the door probe fails -- the caller then emits no
    row rather than fabricating a count. (0, None) when both folders
    are empty or absent.
    """
    b64 = base64.b64encode(BUS_BACKLOG_PROBE.encode("utf-8")).decode("ascii")
    try:
        proc = subprocess.run(
            [str(SSH_DOOR), f"printf %s '{b64}' | base64 -d | python3 -"],
            capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            return None
        entries = json.loads(proc.stdout)
    except (subprocess.SubprocessError, OSError, ValueError):
        return None
    if not entries:
        return (0, None)
    oldest = min(e["mtime"] for e in entries)
    start = datetime.fromtimestamp(oldest, timezone.utc).astimezone(CST).isoformat(timespec="seconds")
    return (len(entries), start)


def bus_backlog_row():
    """One OBSIDIAN row for the node's queued/in-flight bus packages."""
    probe = bus_backlog()
    if not probe or probe[0] == 0:
        return None
    count, start = probe
    return {
        "item": f"ymfm bus backlog - {count} packages queued/in-flight",
        "owner": "OBSIDIAN",
        "eta": "~1d est",
        "note": "node bus inbox + doing \u2014 packages waiting on the claim loop",
        "start": start,
    }


def group_outstanding(rows, per_agent=5):
    """Group outstanding rows by owner (Robb, 2026-11-28 19:14 — the
    flat oldest-first list buried every other seat under Rex's pen
    queue). Each owner's group is headed by a count line in the same
    row shape ("46 queued \u2014 top 5 shown") and capped at the owner's
    oldest `per_agent` items (start ascending, undated rows last,
    stable). Groups are ordered by queue depth descending, ties by
    owner name so the render is deterministic."""
    groups = {}
    for r in rows:
        groups.setdefault(r["owner"], []).append(r)
    out = []
    for owner in sorted(groups, key=lambda o: (-len(groups[o]), o)):
        items = sorted(groups[owner],
                       key=lambda r: (r.get("start") is None,
                                      r.get("start") or ""))
        n = len(items)
        label = (f"{n} queued - top {per_agent} shown" if n > per_agent
                 else f"{n} queued")
        # Header ETA = the queue's drain time: the longest item ETA in
        # the group (Robb 2026-11-28 22:13 — headers carry ETAs too).
        item_days = [(eta_days(r.get("eta")), " est" in str(r.get("eta") or ""))
                     for r in items]
        item_days = [(d, e) for d, e in item_days if d is not None]
        if item_days:
            dmax, emax = max(item_days)
            header_eta = f"~{dmax}d est" if emax else f"~{dmax}d"
        else:
            header_eta = "~2d est"
        out.append({
            "item": label,
            "owner": owner,
            "eta": header_eta,
            "note": "group header \u2014 this agent's queue depth",
            "start": None,
        })
        out.extend(items[:per_agent])
    return out


def build_payload():
    registers = load_json(REGISTERS)
    report = load_json(AGENT_REPORT)
    board = load_json(BOARD)

    input_files, output_files = pen_files()
    input_names = [f["Name"] for f in input_files]
    output_names = [f["Name"] for f in output_files]
    input_modtimes = {f["Name"]: f.get("ModTime") for f in input_files}
    pending = pen_outstanding(input_names, output_names)
    pace = pen_return_pace(output_files)

    # Pen rows drain oldest-first: each row's ETA is its position in
    # the queue at the trailing return pace (measured), or the labeled
    # plan estimate when no return landed in the trailing 24h.
    pending_sorted = sorted(
        pending,
        key=lambda n: (modtime_to_start(input_modtimes.get(n)) is None,
                       modtime_to_start(input_modtimes.get(n)) or ""))
    pen_eta = {}
    for i, name in enumerate(pending_sorted):
        if pace > 0:
            pen_eta[name] = f"~{max(1, math.ceil((i + 1) / pace))}d"
        else:
            pen_eta[name] = "~3d est"
    pen_note = ("return pending \u2014 ETA at trailing return pace (returns in trailing 24h)"
                if pace > 0 else
                "return pending \u2014 ETA est: in-session drain at current tempo")
    outstanding = [
        {
            "item": name,
            "owner": "Rex",
            "eta": pen_eta[name],
            "note": pen_note,
            "start": modtime_to_start(input_modtimes.get(name)),
        }
        for name in pending
    ]
    # Every other seat's queue, in the same row shape: open work-graph
    # tasks by executor, courier packets in flight, the node bus backlog.
    outstanding.extend(graph_outstanding())
    outstanding.extend(courier_outstanding())
    bus_row = bus_backlog_row()
    if bus_row:
        outstanding.append(bus_row)
    gate_start = None
    for name in input_names:
        if name.startswith("ARCH-000113"):
            gate_start = modtime_to_start(input_modtimes.get(name))
            break
    outstanding.append({
        "item": "ARCH-000114 \u2014 Compliance Governor build (GOV-100 chain)",
        "owner": "Rex",
        "eta": "~4d est",
        "note": "gated on ARCH-000113 RESULT \u2014 ETA est: gate clear + build at current tempo",
        "start": gate_start,
    })
    # BLOCKED seats from the assignment board: enabling builds owned by Phoenix.
    blocked_notes = {
        "Logan": "blocked \u2014 enabling build owed: Logan context-meter build (Phoenix queue); unmetered = unrouted until it exists; Copilot credits reset Mon 2026-11-30 18:00 CST",
    }
    # Logan's ETA is a calendar computation, not an estimate: days to
    # the Mon 2026-11-30 18:00 CST credits reset that gates the burst.
    logan_reset = datetime(2026, 11, 30, 18, 0, tzinfo=CST)
    logan_days = max(1, math.ceil(
        (logan_reset - datetime.now(CST)).total_seconds() / 86400))
    for seat in board["seats"]:
        if seat.get("state") == "BLOCKED" and seat["name"] in blocked_notes:
            outstanding.append({
                "item": f"{seat['name']} seat blocked",
                "owner": "Phoenix",
                "eta": f"~{logan_days}d",
                "note": blocked_notes[seat["name"]],
                "start": LOGAN_BLOCK_START,
            })
    outstanding.append({
        "item": "NTFY alert fault (phone-side)",
        "owner": "Robb",
        "eta": "~1d est",
        "note": "app-side check owed \u2014 ntfy app subscription / battery / notification settings on the phone; server proven good",
        "start": NTFY_START,
    })

    seats = board["seats"]
    rex = next(a for a in report["agents"] if a["name"] == "Rex")
    sheet3_states = {}
    for row in registers["sheet3"]["rows"]:
        sheet3_states[row[2]] = sheet3_states.get(row[2], 0) + 1

    metrics = {
        "seats_working": sum(1 for s in seats if s.get("state") == "WORKING"),
        "seats_blocked": sum(1 for s in seats if s.get("state") == "BLOCKED"),
        "pen_rows_open": len(pending),
        "pen_input_total": len(input_names),
        "pen_output_total": len(output_names),
        "rex_budget_used_pct": rex["used_pct"],
        "grok_spend_cumulative_usd": grok_spend_total(),
        "sheet3_rows_by_state": sheet3_states,
    }

    # Built last: row 3's utilization window ends at its probe time,
    # which should sit within seconds of generated_at so the battery
    # can recompute the same window from the payload timestamp.
    imperatives = build_imperatives(pending_count=len(pending),
                                    returns_per_day=pace)

    return {
        "generated_at": datetime.now(CST).isoformat(timespec="seconds"),
        "eta_basis": ETA_BASIS,
        "imperatives": imperatives,
        "metrics": metrics,
        "outstanding": group_outstanding(outstanding),
    }


def push(local_path):
    raw = Path(local_path).read_bytes()
    local_sha = hashlib.sha256(raw).hexdigest()
    b64 = base64.b64encode(raw).decode("ascii")
    subprocess.run(
        [str(SSH_DOOR), f"echo {b64} | base64 -d > {REMOTE_PATH}"],
        capture_output=True, text=True, timeout=180, check=True,
    )
    proc = subprocess.run(
        [str(SSH_DOOR), f"sha256sum {REMOTE_PATH}"],
        capture_output=True, text=True, timeout=180, check=True,
    )
    remote_sha = proc.stdout.split()[0]
    if remote_sha != local_sha:
        raise RuntimeError(f"push hash mismatch: local {local_sha} remote {remote_sha}")
    return local_sha


def main():
    payload = build_payload()
    OUT_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOCAL, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
        f.write("\n")
    sha = push(OUT_LOCAL)
    print(f"wrote {OUT_LOCAL}")
    print(f"pushed {REMOTE_PATH} sha256={sha} (read-back verified)")


if __name__ == "__main__":
    main()
