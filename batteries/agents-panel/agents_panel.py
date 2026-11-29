#!/usr/bin/env python3
"""AGENTS panel data generator for the ymfm NodeWatch dashboard.

Computes one brief record per non-CLOSED seat, plus a second row group
of infrastructure resources (the ymfm WSL instance, its local models,
and the GitHub account), and pushes agents.json to ymfm at
/mnt/c/Users/cesco/bus/agents.json through the SSH door, where
NodeWatch reads it. Phone-side only; never edits anything else on ymfm.
Every row carries a "kind": "seat" or "resource".

Honesty rules (never fabricate):
- cap_pct comes only from AGENT-REPORT used_pct when it is numeric;
  UNMETERED / UNCAPPED / UNKNOWN seats get null (renders as an em dash).
- Rex capacity is the work laptop's 20 logical processors (measured
  2026-11-28). Live CLI sessions are not directly observable phone-side:
  live = 1 (a floor, proven by the newest pen INTAKE-ALIVE heartbeat
  being less than 10 minutes old) and free = 20 - live. The panel shows
  capacity honestly rather than implying a single-thread seat.
- Groq / Cami live counts only a courier process actually running on
  this machine; unprovable in-flight means live = 0, free = cap.
- Grok has no per-call timestamps in his ledger, so done_hr is a delta
  of ledger row counts against timestamped snapshots (seeded from the
  AGENT-REPORT live probe, then this tool's own state file). A delta is
  only counted over a window fully inside the last 60 minutes.
- Every row also carries "tasks": an ALL-TIME tasks-executed count.
  Every seat's and resource's executions are logged somewhere, so the
  count is always a real number sourced from that log — never null,
  never an estimate (Robb, 2026-11-28 17:42/17:43 CST; zero is a real
  number). Resource done_hr follows the same rule (17:46): UBUNTU and
  the model rows count trailing-hour bus dispositions from the same
  outbox records that feed their tasks counters, and GITHUB counts
  Actions runs from its append-only ledger plus a live commit count
  through the GitHub connector (github_stats). Counts persist in state.json under "tasks": seeded once
  from the verified 2026-11-28 records (see TASKS_SEEDS), then
  incremented from the same event sources that feed done_hr — source
  high-water marks for the log-count seats, a seen-set of returned
  ARCH ids for Rex, and a counted-set of bus record ids for the ymfm
  rows, so a re-run over the same records never double-counts. The
  per-row log source is named in state under tasks.sources.
"""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

CST = ZoneInfo("America/Chicago")
HOME = os.path.expanduser("~")
ASN = os.path.join(HOME, "workspace", "agent-system-notes")
AGENT_REPORT = os.path.join(ASN, "imperatives", "AGENT-REPORT.json")
BOARD = os.path.join(ASN, "imperatives", "ASSIGNMENT-BOARD.json")
COURIER_LOG = os.path.join(HOME, "workspace", "courier", "courier.log")
GROK_LEDGER = os.path.join(ASN, "grok-seat", "spend-ledger.tsv")
AUDITS_DIR = os.path.join(ASN, "audits")
GROK_LOOP_LOG = os.path.join(AUDITS_DIR, "grok-loop-log.md")
CRANK_LOG = os.path.join(AUDITS_DIR, "crank-log.md")
BURST_LOG = os.path.join(AUDITS_DIR, "burst-log.md")
SEAT_POKER_LOG = os.path.join(HOME, "workspace", "toolshop",
                              "seat-poker", "log.jsonl")
AGENTS_LIVE = os.path.join(ASN, "imperatives", "agents-live.json")
# An API seat with a work record inside this window is LIVE (Robb,
# 2026-11-28 22:56: the seats worked for an hour while the panel read
# IDLE, because LIVE came only from courier/ledger signals). The
# audit logs are the seats' own records; 15 min at a 5-min panel
# cadence means two consecutive silent runs before a seat idles.
LIVE_WINDOW = timedelta(minutes=15)
MOTION_LEDGER = os.path.join(ASN, "spine", "motion-ledger.tsv")
DRIVE_CLIENT = os.path.join(ASN, "drive-worker-client.py")
SSH = os.path.join(ASN, "fleet", "ymfm", "ymfm-ssh.sh")
PEN_OUTPUT_FOLDER = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"
LOCAL_OUT = os.path.join(ASN, "imperatives", "agents.json")
STATE_FILE = os.path.join(HOME, "workspace", "toolshop", "agents-panel", "state.json")
PEN_STATE_FILE = os.path.join(HOME, "workspace", "toolshop", "agents-panel",
                              "agents-panel-state.json")
REMOTE_PATH = "/mnt/c/Users/cesco/bus/agents.json"
LOOP_FILES = {
    "phoenix-lex-loop": os.path.join(
        HOME, "workspace", "goals", "agent-bridge-mailbox-and-drive-watches",
        "crons", "minutely", "phoenix-lex-loop__interval@5m.md"),
    "blast-radius-keep-working": os.path.join(
        HOME, "workspace", "goals", "blast-radius-keep-working-loop",
        "crons", "minutely", "blast-radius-keep-working__interval@5m.md"),
}
SEATS = ["Phoenix", "Rex", "Grok", "Groq", "Cami", "Nova", "Logan"]
MODELS = [("QWEN", "qwen2.5:7b-instruct"), ("LLAMA", "llama3.2:3b"),
          ("EMBED", "nomic-embed-text")]
# Functional display names for the model rows (Robb, 2026-11-28 18:10).
# Internal keys (counts, state, seeds) stay QWEN/LLAMA/EMBED and the real
# model ids stay in MODELS, so counting and routing remain exact.
MODEL_DISPLAY = {"QWEN": "SAGE", "LLAMA": "DART", "EMBED": "ATLAS"}
# Same display-name rule for the non-model resources (Robb, 2026-11-28
# 18:11): BEDROCK the node foundation, FORGE where code is kept and
# built, FLARE the disposable edge. Internal keys stay UBUNTU/GITHUB/
# CLOUDFLARE everywhere in state and counting.
RESOURCE_DISPLAY = {"UBUNTU": "OBSIDIAN", "GITHUB": "FORGE",
                    "CLOUDFLARE": "FLARE"}
ROW_COUNT_KEY = {v: k for k, v in
                 list(MODEL_DISPLAY.items()) + list(RESOURCE_DISPLAY.items())}

# Pre-alias identity shown in the watch's RESOURCE column (Robb,
# 2026-11-28 19:16): what each display name actually is. Keyed by
# display name (the rows' name field); the watch prefers this field
# over its own fallback map when present.
RESOURCE_ID = {
    "Phoenix": "Muse",
    "Rex": "Claude Code",
    "Grok": "xAI Grok",
    "Groq": "Groq",
    "Cami": "Gemini",
    "Nova": "MS 365 Copilot",
    "Logan": "GitHub Copilot",
    "OBSIDIAN": "Ubuntu WSL2",
    "SAGE": "Qwen 2.5 7B",
    "DART": "Llama 3.2 3B",
    "ATLAS": "Nomic Embed",
    "FORGE": "GitHub",
    "FLARE": "Cloudflare",
}
GITHUB_ACCOUNT = "blastRadiusCiCd"
GITHUB_OWNER = "blastRadiusCiCd"
GITHUB_REPO = "blastRadius"
GITHUB_ACCOUNT_ID = "297c10865c5d45f0a553bbea93b5ea60"
GITHUB_CLI = "/opt/hatch/bin/github"
GITHUB_LEDGER = os.path.join(HOME, "workspace", "toolshop", "agents-panel",
                             "github-ledger.jsonl")
REX_CAP = 20     # work laptop logical processors (measured 2026-11-28)
COURIER_CAP = 1  # courier is serial per seat
GROK_CAP = 1     # API calls are serial

# --- All-time TASKS EXECUTED counters (Robb, 2026-11-28 17:40-17:43) ---
LOGAN_LEDGER = os.path.join(HOME, "workspace", "toolshop", "logan-meter",
                            "usage-ledger.jsonl")
CF_CALL_LOG = os.path.join(HOME, "workspace", "toolshop", "cloudflare-worker",
                           "call-log.jsonl")
CF_WORKER_URL = "https://fleet-transform.cesconsulting08.workers.dev"
BUS_OUTBOX = "/mnt/c/Users/cesco/bus/outbox"
BUS_HARVEST_CUTOFF = "2026-11-28T17:25:00-06:00"  # ymfm harvest verified 17:25 CST
MODEL_TO_ROW = {"qwen2.5:7b-instruct": "QWEN", "llama3.2:3b": "LLAMA",
                "nomic-embed-text": "EMBED"}
# Seeds: verified totals as of 2026-11-28 17:40 CST (seats) / the 17:25
# CST harvest (ymfm rows). Applied exactly once; see TASKS_SOURCES.
TASKS_SEEDS = {
    "Phoenix": 8,    # motion-ledger TOOL_COMMITTED rows, counted 17:41
    "Rex": 14,       # distinct ARCHes with return artifacts, listing 17:31
    "Grok": 5,       # the five completed reviews of 2026-11-28
    "Groq": 9,       # courier.log all-time OK completions, counted 17:41
    "Cami": 57,      # courier.log all-time OK completions, counted 17:41
    "Nova": 0,       # no return filings on record in pen OUTPUT
    "Logan": 0,      # meter ledger exists (17:32) but holds no items yet
    "UBUNTU": 42,    # bus packages harvested 17:25
    "QWEN": 0,       # no production bus result names qwen yet
    "LLAMA": 13,     # harvest: result records naming llama3.2:3b
    "EMBED": 11,     # harvest: result records naming nomic-embed-text
    "GITHUB": 0,     # seed only — github_stats overrides from the ledger each run
    "CLOUDFLARE": 4,  # deploy smoke batch 2026-11-28 18:08 (4 endpoints)
}
# Source totals observed at seed time; later deltas add on top.
TASKS_SEED_MARKS = {"phoenix_committed": 8, "grok_rows": 80,
                    "groq_ok": 9, "cami_ok": 57, "logan_rows": 0,
                    "nova_filings": 0, "cloudflare_calls": 4,
                    "grok_audit": 0, "groq_audit": 0, "cami_audit": 0}
# The 14 ARCH ids behind the Rex seed (pen OUTPUT listing, 2026-11-28 17:31).
REX_SEED_ARCHES = {"000072", "000075", "000076", "000078", "000079",
                   "000080", "000081", "000082", "000083", "000084",
                   "000101", "000103", "000104", "000105"}
TASKS_SOURCES = {
    "Phoenix": "spine motion ledger TOOL_COMMITTED rows "
               "(agent-system-notes/spine/motion-ledger.tsv)",
    "Rex": "pen OUTPUT return artifacts (ARCH-*-RESULT* / *-RETURN-BUNDLE*) "
           "- distinct ARCHes; INTAKE-ALIVE/CLASSIFIED records corroborate",
    "Grok": "saved review replies under agent-system-notes (graph review, "
            "faster-route, scope-lock, done-audit, pen-router verdict); "
            "increments track grok-seat/spend-ledger.tsv rows; plus audit "
            "activity: grok-loop passes + crank completed outputs "
            "(audits/grok-loop-log.md, audits/crank-log.md) and seat-poker "
            "completions (toolshop/seat-poker/log.jsonl)",
    "Groq": "courier dispatch log OK completions (~/workspace/courier/"
            "courier.log, FOR-GROQ__ checker packets); plus burst verdicts "
            "(audits/burst-log.md DONE lines, timed by the verdict files) "
            "and seat-poker completions (toolshop/seat-poker/log.jsonl)",
    "Cami": "courier dispatch log OK completions (~/workspace/courier/"
            "courier.log, FOR-CAMI__ checker packets); plus burst verdicts "
            "(audits/burst-log.md DONE lines, timed by the verdict files) "
            "and seat-poker completions (toolshop/seat-poker/log.jsonl)",
    "Nova": "pen OUTPUT return filings attributable to Nova (none on record)",
    "Logan": "logan-meter ledger (toolshop/logan-meter/usage-ledger.jsonl) "
             "- item rows; meter landed 2026-11-28 17:32, no metered items yet",
    "UBUNTU": "ymfm bus outbox (C:\\Users\\cesco\\bus\\outbox) - every "
              "completed package folder (claim-loop dispositions)",
    "QWEN": "ymfm bus outbox result.json records naming qwen2.5:7b-instruct",
    "LLAMA": "ymfm bus outbox result.json records naming llama3.2:3b",
    "EMBED": "ymfm bus outbox result.json records naming nomic-embed-text",
    "GITHUB": "GitHub connector list_commits on blastRadiusCiCd/"
              "blastRadius (commit count, queried live each run); "
              "Actions runs from the append-only ledger toolshop/"
              "agents-panel/github-ledger.jsonl — no reviewed "
              "connector read tool exposes workflow runs",
    "CLOUDFLARE": "fleet-transform Worker call log (toolshop/"
                  "cloudflare-worker/call-log.jsonl) via flare.py, the "
                  "only caller path - prod job records only; tasks = "
                  "distinct jobs with a DONE attempt (derived, mirroring "
                  "flare.py status); live = non-terminal attempts",
}


def parse_ts(text):
    """Parse an ISO timestamp with any offset; return aware datetime or None."""
    cleaned = re.sub(r"(\.\d{6})\d+", r"\1", text.strip())  # >6-digit fractions
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=CST)
    return dt


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cap_pct_by_seat(report):
    out = {}
    for agent in report.get("agents", []):
        used = agent.get("used_pct")
        out[agent["name"]] = used if isinstance(used, (int, float)) else None
    return out


def board_states(board):
    return {seat["name"]: seat["state"] for seat in board.get("seats", [])}


def courier_stats(now):
    """Per-seat OK completions in the last 60 min from courier.log."""
    done = {"GROQ": 0, "CAMI": 0}
    cutoff = now - timedelta(minutes=60)
    try:
        with open(COURIER_LOG, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError:
        return done
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            continue
        seat, status = parts[1].upper(), parts[3].upper()
        if seat not in done or status != "OK":
            continue
        ts = parse_ts(parts[0])
        if ts is not None and cutoff <= ts <= now:
            done[seat] += 1
    return done


def courier_running():
    """True if a courier.py process is alive on this machine right now."""
    me = str(os.getpid())
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or pid == me:
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as fh:
                cmd = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        if "courier.py" in cmd:
            return True
    return False


def grok_stats(now, report):
    """Ledger row count, live flag (mtime < 2 min), done_hr via snapshots."""
    rows = 0
    mtime = None
    try:
        with open(GROK_LEDGER, encoding="utf-8", errors="replace") as fh:
            rows = sum(1 for ln in fh if ln.strip()) - 1  # minus header
        mtime = datetime.fromtimestamp(os.path.getmtime(GROK_LEDGER), tz=timezone.utc)
    except OSError:
        pass
    live = 1 if (mtime is not None and (now - mtime) < timedelta(minutes=2)) else 0

    snapshots = []
    if os.path.exists(STATE_FILE):
        try:
            snapshots = load_json(STATE_FILE).get("grok_snapshots", [])
        except (OSError, ValueError):
            snapshots = []
    if not snapshots:
        # Seed from the AGENT-REPORT live probe (timestamped row count).
        probe = report.get("live_probe_resolutions", {})
        gen = None
        raw_gen = report.get("generated_at_cst", "")  # e.g. "2026-11-28 16:33 CST"
        if raw_gen:
            cleaned = raw_gen.replace(" CST", "").strip().replace(" ", "T", 1)
            if len(cleaned) == 16:
                cleaned += ":00"
            gen = parse_ts(cleaned + "-06:00")
        if gen is not None and isinstance(probe.get("grok_calls_total"), int):
            snapshots = [{"ts": gen.timestamp(), "rows": probe["grok_calls_total"]}]
    cutoff = (now - timedelta(minutes=60)).timestamp()
    in_window = [s for s in snapshots if cutoff <= s["ts"] <= now.timestamp()]
    done_hr = 0
    if in_window:
        base = min(in_window, key=lambda s: s["ts"])
        done_hr = max(0, rows - base["rows"])
    snapshots.append({"ts": now.timestamp(), "rows": rows})
    snapshots = [s for s in snapshots if s["ts"] > (now - timedelta(hours=3)).timestamp()]
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            state = load_json(STATE_FILE)
        except (OSError, ValueError):
            state = {}
    state["grok_snapshots"] = snapshots
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)
    return rows, live, done_hr


def _cst_dt(date_s, time_s):
    try:
        return datetime.strptime(f"{date_s} {time_s}",
                                 "%Y-%m-%d %H:%M").replace(tzinfo=CST)
    except ValueError:
        return None


def grok_loop_events(path=GROK_LOOP_LOG):
    """Grok loop passes: '- 2026-11-28 22:46 CST: pass N ...' lines."""
    events = []
    try:
        lines = open(path, encoding="utf-8", errors="replace").readlines()
    except OSError:
        return events
    for line in lines:
        m = re.match(r"- (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) CST: pass \d+", line)
        if m:
            dt = _cst_dt(m.group(1), m.group(2))
            if dt is not None:
                events.append(dt)
    return events


def crank_events(path=CRANK_LOG):
    """Grok crank outputs: '- crank-*.txt' bullets not marked FAILED,
    timed by the first timestamp on their section header (## or the
    H1 title). FAILED bullets and prose do not count."""
    events = []
    try:
        lines = open(path, encoding="utf-8", errors="replace").readlines()
    except OSError:
        return events
    section_ts = None
    for line in lines:
        if line.startswith("#"):
            m = re.search(r"(\d{4}-\d{2}-\d{2})[^\n]*?(\d{2}:\d{2})", line)
            if m:
                section_ts = _cst_dt(m.group(1), m.group(2)) or section_ts
            continue
        if re.match(r"- crank-\S+\.txt", line) and "FAILED" not in line:
            events.append(section_ts)
    return events


def burst_events(path=BURST_LOG, audits_dir=AUDITS_DIR):
    """Groq/Cami burst verdicts: '- Groq: DONE' / '- Cami: DONE' lines
    under 'N. JOB TITLE' headers. Each event is timed by its verdict
    file (audits/burst-<slug>-<seat>-*.txt) mtime, falling back to the
    burst log's own mtime. Returns {seat: [datetime]}."""
    out = {"Groq": [], "Cami": []}
    try:
        lines = open(path, encoding="utf-8", errors="replace").readlines()
        log_mtime = datetime.fromtimestamp(os.path.getmtime(path),
                                           tz=timezone.utc)
    except OSError:
        return out
    slug = None
    for line in lines:
        m = re.match(r"\d+\.\s+(.+?)\s*$", line)
        if m:
            slug = m.group(1).strip().lower().replace(" ", "-")
            continue
        m = re.match(r"\s+- (Groq|Cami): DONE", line)
        if m and slug:
            seat = m.group(1)
            ts = log_mtime
            try:
                cands = [f for f in os.listdir(audits_dir)
                         if f.startswith(f"burst-{slug}-{seat.lower()}-")
                         and f.endswith(".txt")]
                if cands:
                    ts = datetime.fromtimestamp(
                        os.path.getmtime(os.path.join(audits_dir, cands[0])),
                        tz=timezone.utc)
            except OSError:
                pass
            out[seat].append(ts)
    return out


def poker_events(path=SEAT_POKER_LOG):
    """Seat-poker records ({ts, seat, event, ok}): completions are
    'closing' records with ok true; any record is activity. Returns
    {seat: {"done": [dt], "activity": [dt]}} for the API seats."""
    out = {s: {"done": [], "activity": []} for s in ("Grok", "Groq", "Cami")}
    try:
        lines = open(path, encoding="utf-8", errors="replace").readlines()
    except OSError:
        return out
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        seat = {"grok": "Grok", "groq": "Groq", "cami": "Cami"}.get(
            str(rec.get("seat") or "").lower())
        ts = parse_ts(str(rec.get("ts") or ""))
        if seat is None or ts is None:
            continue
        out[seat]["activity"].append(ts)
        if rec.get("event") == "closing" and rec.get("ok"):
            out[seat]["done"].append(ts)
    return out


def audit_activity(now, loop_path=GROK_LOOP_LOG, crank_path=CRANK_LOG,
                   burst_path=BURST_LOG, poker_path=SEAT_POKER_LOG,
                   audits_dir=AUDITS_DIR):
    """Per-seat audit-log activity for the API seats (Robb, 2026-11-28
    22:56): {seat: {total, done_hr, live}} where total counts completed
    work records (loop passes, crank outputs, burst verdicts, poker
    completions), done_hr the completions inside the trailing hour,
    and live is 1 when any record (completion or poker start) lands
    inside LIVE_WINDOW."""
    poker = poker_events(poker_path)
    burst = burst_events(burst_path, audits_dir)
    completions = {
        "Grok": [dt for dt in grok_loop_events(loop_path) if dt is not None]
                + [dt for dt in crank_events(crank_path) if dt is not None]
                + poker["Grok"]["done"],
        "Groq": burst["Groq"] + poker["Groq"]["done"],
        "Cami": burst["Cami"] + poker["Cami"]["done"],
    }
    totals = {
        # Crank bullets under a header with no parseable timestamp
        # still count toward the total (total only, never hr/live).
        "Grok": len(grok_loop_events(loop_path)) + len(crank_events(crank_path))
                + len(poker["Grok"]["done"]),
        "Groq": len(burst["Groq"]) + len(poker["Groq"]["done"]),
        "Cami": len(burst["Cami"]) + len(poker["Cami"]["done"]),
    }
    out = {}
    hr_cut = now - timedelta(minutes=60)
    live_cut = now - LIVE_WINDOW
    for seat in ("Grok", "Groq", "Cami"):
        activity = completions[seat] + poker[seat]["activity"]
        out[seat] = {
            "total": totals[seat],
            "done_hr": sum(1 for dt in completions[seat]
                           if hr_cut <= dt <= now),
            "live": 1 if any(live_cut <= dt <= now for dt in activity) else 0,
        }
    return out


def motion_done_hr(now):
    cutoff = now - timedelta(minutes=60)
    count = 0
    try:
        with open(MOTION_LEDGER, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                ts = parse_ts(line.split("\t", 1)[0])
                if ts is not None and cutoff <= ts <= now:
                    count += 1
    except OSError:
        pass
    return count


def phoenix_live():
    live = 0
    for path in LOOP_FILES.values():
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                head = fh.read(2048)
        except OSError:
            continue
        for line in head.splitlines():
            if line.strip().lower() == "enabled: true":
                live += 1
                break
    return live


def pen_output_live(now):
    """List pen OUTPUT via the ymfm Drive worker client.

    Returns (done_hr, intake_age_seconds or None, rex_arches, nova_count).
    done_hr counts RESULT / CLASSIFIED / DEFECT items modified in the
    last 60 minutes; intake age is from the newest INTAKE-ALIVE item.
    rex_arches is the set of ARCH ids holding a return artifact
    (RESULT / RETURN-BUNDLE item; CLASSIFIED sidecars are not returns);
    nova_count is the number of items attributable to Nova.
    """
    proc = subprocess.run(
        [sys.executable, DRIVE_CLIENT, "list", "--folder", PEN_OUTPUT_FOLDER],
        capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"drive-worker list failed: {proc.stderr.strip()[:300]}")
    listing = json.loads(proc.stdout)
    files = listing.get("files", [])
    cutoff = now - timedelta(minutes=60)
    done_hr = 0
    newest_intake = None
    rex_arches = set()
    nova_count = 0
    for item in files:
        name = item.get("Name", "")
        upper = name.upper()
        if "NOVA" in upper:
            nova_count += 1
        match = re.search(r"ARCH-(\d{6})", upper)
        if match and ("RESULT" in upper or "RETURN-BUNDLE" in upper):
            rex_arches.add(match.group(1))
        ts = parse_ts(item.get("ModTime", ""))
        if ts is None:
            continue
        if "INTAKE-ALIVE" in upper:
            if newest_intake is None or ts > newest_intake:
                newest_intake = ts
        if any(tag in upper for tag in ("RESULT", "CLASSIFIED", "DEFECT")):
            if cutoff <= ts <= now:
                done_hr += 1
    age = None
    if newest_intake is not None:
        age = (now - newest_intake).total_seconds()
    return done_hr, age, rex_arches, nova_count


def _pen_snapshot(done_hr, intake_age, rex_arches, nova_count, now):
    intake_ts = None
    if intake_age is not None:
        intake_ts = (now - timedelta(seconds=intake_age)).astimezone(
            CST).isoformat(timespec="seconds")
    return {
        "done_hr": int(done_hr),
        "intake_ts": intake_ts,
        "rex_arches": sorted(rex_arches),
        "nova_count": int(nova_count),
        "fetched_at": now.astimezone(CST).isoformat(timespec="seconds"),
    }


def _save_pen_snapshot(snapshot, path):
    try:
        tmp = f"{path}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(snapshot, fh, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
    except OSError:
        pass  # a failed snapshot write must not kill the run either


def _valid_pen_snapshot(doc):
    if not isinstance(doc, dict):
        return None
    try:
        done_hr = int(doc["done_hr"])
        nova_count = int(doc["nova_count"])
        arches = {str(a) for a in doc["rex_arches"]}
        fetched_at = str(doc["fetched_at"])
        intake_ts = doc.get("intake_ts")
        if intake_ts is not None:
            intake_ts = str(intake_ts)
            if parse_ts(intake_ts) is None:
                return None
        if parse_ts(fetched_at) is None:
            return None
    except (KeyError, TypeError, ValueError):
        return None
    return {"done_hr": done_hr, "intake_ts": intake_ts,
            "rex_arches": arches, "nova_count": nova_count,
            "fetched_at": fetched_at}


def _legacy_pen_snapshot():
    """Last published pen-derived counts, used only when no pen state
    file exists yet: Rex done_hr + generated_at from the last agents
    payload, Rex's seen return ARCHes and Nova's last observed filing
    count from the tasks state. The intake timestamp was never stored,
    so it stays None (Rex reads not-live rather than guessing)."""
    try:
        doc = load_json(LOCAL_OUT)
        state = load_json(STATE_FILE)
        rex_row = next(r for r in doc["rows"] if r.get("name") == "Rex")
        tasks = state["tasks"]
        return _valid_pen_snapshot({
            "done_hr": int(rex_row["done_hr"]),
            "intake_ts": None,
            "rex_arches": list(tasks["rex_seen"]),
            "nova_count": int(tasks["marks"]["nova_filings"]),
            "fetched_at": str(doc["generated_at"]),
        })
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return None


def _load_pen_snapshot(path):
    try:
        snap = _valid_pen_snapshot(load_json(path))
    except (OSError, ValueError):
        snap = None
    return snap if snap is not None else _legacy_pen_snapshot()


def pen_output(now, state_path=PEN_STATE_FILE, live_fetch=None):
    """Pen OUTPUT counts that degrade instead of dying (2026-11-29:
    the runtime exec fault denies the nested drive-worker spawn with
    Errno 13 for minutes at a time, and the unguarded call killed the
    whole generator on ~80 consecutive keeper attempts while every
    other source was fine). Any live-fetch failure — spawn denial,
    nonzero exit, timeout, unparseable output — falls back to the
    last successful counts persisted in agents-panel-state.json,
    returned with a provenance string so the panel marks them carried
    (pen counts as of <fetched_at>), never as fresh-counted. A success
    refreshes the state file. Returns (done_hr, intake_age_seconds or
    None, rex_arches, nova_count, provenance or None)."""
    fetch = live_fetch if live_fetch is not None else pen_output_live
    try:
        done_hr, age, rex_arches, nova_count = fetch(now)
    except Exception as exc:  # spawn/timeout/exit/parse — degrade, don't die
        snap = _load_pen_snapshot(state_path)
        if snap is None:
            raise
        age = None
        if snap["intake_ts"] is not None:
            intake = parse_ts(snap["intake_ts"])
            if intake is not None:
                age = (now - intake).total_seconds()
        provenance = (f"pen counts carried from last successful fetch "
                      f"as of {snap['fetched_at']} "
                      f"(live fetch failed: {type(exc).__name__})")
        return (snap["done_hr"], age, snap["rex_arches"],
                snap["nova_count"], provenance)
    _save_pen_snapshot(
        _pen_snapshot(done_hr, age, rex_arches, nova_count, now), state_path)
    return done_hr, age, rex_arches, nova_count, None


def courier_totals():
    """All-time OK completions per seat from courier.log (seed marks and
    increments for the Groq / Cami tasks counters)."""
    totals = {"GROQ": 0, "CAMI": 0}
    try:
        with open(COURIER_LOG, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError:
        return totals
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            continue
        seat, status = parts[1].upper(), parts[3].upper()
        if seat in totals and status == "OK":
            totals[seat] += 1
    return totals


def motion_total():
    """All-time TOOL_COMMITTED rows in the spine motion ledger."""
    count = 0
    try:
        with open(MOTION_LEDGER, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                fields = line.rstrip("\n").split("\t")
                if len(fields) >= 3 and fields[2] == "TOOL_COMMITTED":
                    count += 1
    except OSError:
        pass
    return count


def logan_rows():
    """Item rows in the logan-meter ledger (absent file = 0 items)."""
    try:
        with open(LOGAN_LEDGER, encoding="utf-8", errors="replace") as fh:
            return sum(1 for ln in fh if ln.strip())
    except OSError:
        return 0


BUS_PROBE = """
import os, json
from datetime import datetime, timezone
base = "/mnt/c/Users/cesco/bus/outbox"
out = []
for name in sorted(os.listdir(base)):
    d = os.path.join(base, name)
    if not os.path.isdir(d):
        continue
    model = None
    ts = None
    rp = os.path.join(d, "result.json")
    if os.path.exists(rp):
        doc = None
        raw = open(rp, "rb").read()
        for enc in ("utf-8-sig", "utf-16"):
            try:
                doc = json.loads(raw.decode(enc))
                break
            except Exception:
                pass
        if isinstance(doc, dict):
            model = doc.get("model")
            ts = doc.get("executed_ts") or doc.get("ack_ts")
    if ts is None:
        ts = datetime.fromtimestamp(os.path.getmtime(d), timezone.utc).isoformat()
    out.append({"id": name, "model": model, "ts": ts})
print(json.dumps(out))
"""


def bus_records():
    """Completed ymfm bus packages via the door: [{id, model, ts}].

    Returns None when the door probe fails — the caller then leaves the
    bus counters untouched (last real counts stand) instead of guessing.
    """
    b64 = base64.b64encode(BUS_PROBE.encode("utf-8")).decode("ascii")
    try:
        proc = door(f"printf %s '{b64}' | base64 -d | python3 -", timeout=120)
        if proc.returncode != 0:
            return None
        records = []
        for rec in json.loads(proc.stdout):
            ts = parse_ts(rec.get("ts", ""))
            if ts is None:
                continue
            records.append({"id": rec["id"], "model": rec.get("model"),
                            "ts": ts})
        return records
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


def seed_tasks(obs):
    """Build the tasks state block exactly once, from TASKS_SEEDS.

    obs carries the current source observations; any Rex return ARCH or
    bus record already past the seed point is folded in by apply_tasks
    right after seeding, so the seeding run cannot double-count.
    """
    return {
        "seeded_at": "2026-11-28T17:40:00-06:00",
        "counts": dict(TASKS_SEEDS),
        "marks": dict(TASKS_SEED_MARKS),
        "rex_seen": sorted(REX_SEED_ARCHES),
        "bus_counted": [],
        "bus_cutoff": BUS_HARVEST_CUTOFF,
        "sources": dict(TASKS_SOURCES),
    }


def apply_tasks(ts_state, obs):
    """Increment the counters in ts_state from one run's observations.

    obs keys: phoenix_committed, grok_rows, groq_ok, cami_ok, logan_rows,
    nova_filings (current source totals), rex_arches (set of ARCH ids),
    bus_records (list of {id, model, ts} or None when unobservable).
    Mark-based seats add max(0, total - mark); Rex adds ARCH ids not in
    rex_seen; bus rows add records past the harvest cutoff whose id is
    not in bus_counted (UBUNTU always, plus the model row when the
    record names a known model). Re-applying the same obs is a no-op.
    Returns the counts dict.
    """
    counts = ts_state["counts"]
    marks = ts_state["marks"]
    # Rows added after the original seeding self-seed on first sight.
    for seat, seed in TASKS_SEEDS.items():
        counts.setdefault(seat, seed)
    for key, mark in TASKS_SEED_MARKS.items():
        marks.setdefault(key, mark)
    for seat, src in TASKS_SOURCES.items():
        ts_state.setdefault("sources", {}).setdefault(seat, src)
    for key, seat in (("phoenix_committed", "Phoenix"),
                      ("grok_rows", "Grok"),
                      ("groq_ok", "Groq"),
                      ("cami_ok", "Cami"),
                      ("grok_audit", "Grok"),
                      ("groq_audit", "Groq"),
                      ("cami_audit", "Cami"),
                      ("logan_rows", "Logan"),
                      ("nova_filings", "Nova")):
        total = obs.get(key)
        if total is None:
            continue
        counts[seat] += max(0, total - marks.get(key, 0))
        marks[key] = max(marks.get(key, 0), total)
    seen = set(ts_state["rex_seen"])
    for arch in obs.get("rex_arches") or ():
        if arch not in seen:
            seen.add(arch)
            counts["Rex"] += 1
    ts_state["rex_seen"] = sorted(seen)
    records = obs.get("bus_records")
    if records is not None:
        cutoff = parse_ts(ts_state["bus_cutoff"])
        counted = set(ts_state["bus_counted"])
        for rec in records:
            if rec["id"] in counted or (cutoff is not None
                                        and rec["ts"] <= cutoff):
                continue
            counted.add(rec["id"])
            counts["UBUNTU"] += 1
            row_name = MODEL_TO_ROW.get(rec.get("model") or "")
            if row_name:
                counts[row_name] += 1
        ts_state["bus_counted"] = sorted(counted)
    return counts


def push(local_path):
    """Push agents.json to ymfm and verify by sha256 read-back."""
    with open(local_path, "rb") as fh:
        payload = fh.read()
    local_hash = hashlib.sha256(payload).hexdigest()
    b64 = base64.b64encode(payload).decode("ascii")
    write = subprocess.run(
        [SSH, f"mkdir -p /mnt/c/Users/cesco/bus && printf %s '{b64}' | base64 -d > {REMOTE_PATH}"],
        capture_output=True, text=True, timeout=120)
    if write.returncode != 0:
        raise RuntimeError(f"push write failed: {write.stderr.strip()[:300]}")
    read = subprocess.run(
        [SSH, f"sha256sum {REMOTE_PATH}"],
        capture_output=True, text=True, timeout=120)
    if read.returncode != 0:
        raise RuntimeError(f"push read-back failed: {read.stderr.strip()[:300]}")
    remote_hash = read.stdout.split()[0].strip()
    return local_hash, remote_hash, remote_hash == local_hash


def door(cmd, timeout=90):
    return subprocess.run([SSH, cmd], capture_output=True, text=True,
                          timeout=timeout)


def bus_done_hr(records, now):
    """Trailing-hour bus completions per resource row, from the same
    outbox records that feed the tasks counters: UBUNTU counts every
    disposition in the last 60 minutes; QWEN / LLAMA / EMBED count the
    records naming their model. An unobservable bus (None) reads as
    zeros — the rows' states carry the BLOCKED signal in that case."""
    done = {"UBUNTU": 0, "QWEN": 0, "LLAMA": 0, "EMBED": 0}
    if not records:
        return done
    cutoff = now - timedelta(minutes=60)
    for rec in records:
        if cutoff <= rec["ts"] <= now:
            done["UBUNTU"] += 1
            row_name = MODEL_TO_ROW.get(rec.get("model") or "")
            if row_name:
                done[row_name] += 1
    return done


def resource_row(name, free, live, state, done_hr):
    return {
        "name": name,
        "kind": "resource",
        "free": free,
        "live": live,
        "cap_pct": None,
        "done_hr": done_hr,
        "state": state,
    }


def ubuntu_row(done_hr):
    """The ymfm WSL instance: door answering + WSL responding = up."""
    try:
        proc = door("echo up", timeout=60)
        up = proc.returncode == 0 and proc.stdout.strip() == "up"
    except (subprocess.SubprocessError, OSError):
        up = False
    return resource_row(RESOURCE_DISPLAY["UBUNTU"], None, 1 if up else 0,
                        "WORKING" if up else "BLOCKED", done_hr)


def ollama_names(text):
    names = []
    for line in text.splitlines()[1:]:  # skip the header row
        parts = line.split()
        if parts:
            names.append(parts[0])
    return names


def model_present(names, model):
    return any(n == model or n.startswith(model + ":") for n in names)


def model_rows(done_map):
    """Local models on ymfm. One heavy model loads at a time there, so a
    loaded model is exclusive: live = 1 for the loaded one, free = 1 for
    an installed model that is not loaded. done_hr comes from the bus
    disposition records (done_map), independent of the ollama probe."""
    try:
        lst = door("ollama list", timeout=120)
        ps = door("ollama ps", timeout=120)
        if lst.returncode != 0 or ps.returncode != 0:
            raise RuntimeError("ollama probe failed")
        installed = ollama_names(lst.stdout)
        loaded = ollama_names(ps.stdout)
    except (subprocess.SubprocessError, OSError, RuntimeError):
        return [resource_row(MODEL_DISPLAY[label], None, 0, "BLOCKED",
                             done_map[label])
                for label, _ in MODELS]
    rows = []
    for label, model in MODELS:
        inst = model_present(installed, model)
        is_loaded = inst and model_present(loaded, model)
        if inst:
            rows.append(resource_row(MODEL_DISPLAY[label],
                                     0 if is_loaded else 1,
                                     1 if is_loaded else 0, "WORKING",
                                     done_map[label]))
        else:
            rows.append(resource_row(MODEL_DISPLAY[label], 0, 0, "BLOCKED",
                                     done_map[label]))
    return rows


def merge_live(rows, now, path=AGENTS_LIVE):
    """Render the LAPTOP-built agents-live.json rows (2026-11-28 23:07):
    per-seat state/live/done_hr/cap_pct derived from the seats' own
    logs by that builder, with provenance. Rules: the file must be
    fresh (< 20 min, the watch's own staleness window) or the merge is
    skipped whole; state and live always win for a covered row;
    done_hr and cap_pct win when the live value is not null; tasks is
    NEVER taken from the live file (its tasks field is a today count,
    while the panel's TASKS column is the all-time counter — the live
    today/hour counts ride as provenance fields instead); provenance
    (last_activity, last_work, counts_60m, counts_today, counts_note,
    source) is attached to the merged row."""
    try:
        doc = load_json(path)
        gen = parse_ts(str(doc.get("generated_at") or ""))
    except (OSError, ValueError):
        return rows
    if gen is None or not (timedelta(0) <= now - gen < timedelta(minutes=20)):
        return rows
    live_by_name = {r.get("name"): r for r in doc.get("rows", [])}
    for row in rows:
        src = live_by_name.get(row["name"])
        if not src:
            continue
        if src.get("state"):
            row["state"] = src["state"]
        if isinstance(src.get("live"), int):
            row["live"] = src["live"]
        if isinstance(src.get("done_hr"), (int, float)) \
                and row["name"] != "FLARE":
            # FLARE keeps the panel's job-based /HR (flare.py status
            # parity, settled 2026-11-28); the live file's call counts
            # ride as provenance (counts_60m / counts_today).
            row["done_hr"] = src["done_hr"]
        if isinstance(src.get("cap_pct"), (int, float)):
            row["cap_pct"] = src["cap_pct"]
        for key in ("last_activity", "last_work", "counts_60m",
                    "counts_today", "counts_note", "source"):
            if key in src:
                row[key] = src[key]
    return rows


def display_state(raw, free, live):
    """Truthful display state (Robb, 2026-11-28 19:18) — the raw
    board state is too coarse to show (nearly every row said WORKING,
    including live=0 rows). WORKING only when live > 0; BLOCKED stays;
    ASSIGNED-QUEUED reads QUEUED; free=0 with live=0 is OFFLINE;
    anything else with capacity is IDLE. Mirrors the derivation
    NodeWatch applied watch-side, so that derivation can retire."""
    if raw == "BLOCKED":
        return "BLOCKED"
    if live and live > 0:
        return "WORKING"
    if raw == "ASSIGNED-QUEUED":
        return "QUEUED"
    if free == 0 and (live or 0) == 0:
        return "OFFLINE"
    return "IDLE"


def _pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def cloudflare_stats(now):
    """fleet-transform Worker job states from its call log:
    (tasks, done_hr, live_attempts) — FLARE final semantics
    (2026-11-28, Grok round-1 SOUND-WITH-FIXES; flare.py status is
    the reference implementation and this mirrors it).

    Only production job records count: a record whose source field is
    present and not "prod" is excluded; pre-field production records
    (FLARE-J1, written before the source field existed) carry no
    source and count, exactly as flare.py status treats them. The
    four legacy smoke lines have no job/attempt key and never count.

    Attempts group by attempt id (pre-attempt records by job); the
    first terminal (done/error/unknown) sticks. Derived states:
    DONE (terminal done with ok — legacy ok fallback: status or
    http_status 200), ERROR, UNKNOWN are terminal; with no terminal,
    a started attempt is PROGRESSING (pid alive, before deadline),
    STALLED (pid alive, past deadline) or ABANDONED (pid dead).
    tasks = distinct jobs with a DONE attempt; done_hr = DONE
    terminals inside the trailing hour; live = attempts in a
    non-terminal derived state. Panel numbers are caller-observed —
    a stateless worker cannot report its own progress.
    Returns (None, 0, 0) when the log is unreadable — the counter
    then stands at its last real value instead of being fabricated."""
    try:
        attempts = {}
        with open(CF_CALL_LOG, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue  # a torn tail line is ignored, never fatal
                src = rec.get("source")
                if src is not None and src != "prod":
                    continue
                key = rec.get("attempt") or rec.get("job")
                if key:
                    attempts.setdefault(key, []).append(rec)
        cutoff = now - timedelta(hours=1)
        done_jobs = set()
        done_hr = 0
        live = 0
        for recs in attempts.values():
            job = recs[0].get("job")
            started = [r for r in recs if r.get("phase") == "started"]
            terminals = [r for r in recs
                         if r.get("phase") in ("done", "error", "unknown")]
            if terminals:
                t = terminals[0]  # first terminal sticks
                ok = t.get("ok")
                if ok is None:  # legacy records predate the ok field
                    ok = t.get("status") == 200 or t.get("http_status") == 200
                if t.get("phase") == "done" and ok:
                    if job:
                        done_jobs.add(job)
                    ts = parse_ts(t.get("ts", ""))
                    if ts is not None and cutoff <= ts <= now:
                        done_hr += 1
                continue
            if started:
                s = started[0]
                deadline = parse_ts(s.get("deadline_ts", ""))
                if _pid_alive(s.get("pid")) and deadline is not None \
                        and now >= deadline:
                    live += 1  # STALLED
                else:
                    live += 1  # PROGRESSING or ABANDONED — both non-terminal
        return len(done_jobs), done_hr, live
    except OSError:
        return None, 0, 0


def cloudflare_row(done_hr, live):
    """Cloudflare fleet-transform Worker (live 2026-11-28 18:08 CST,
    CLOUDFLARE-FLEET-T2: all four endpoints smoke-tested). State stands
    on that live verification, as with GITHUB's recorded state; tasks,
    done_hr and live (open jobs) come from the call log
    (cloudflare_stats)."""
    return resource_row(RESOURCE_DISPLAY["CLOUDFLARE"], None, live,
                        "WORKING", done_hr)


def github_ledger():
    """Append-only GitHub observation ledger (github-ledger.jsonl):
    'run' lines record observed Actions runs, 'snapshot' lines record
    verified totals. Returns the parsed records (possibly empty)."""
    records = []
    try:
        with open(GITHUB_LEDGER, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return records


def github_stats(now, state):
    """FORGE numbers from real sources (Robb, 2026-11-29 00:28 — a
    wrong zero is a counting defect): commits counted live each run
    through the GitHub connector (list_commits on the repo); Actions
    runs counted from the append-only ledger (no reviewed connector
    read tool exposes workflow runs). A failed query carries the last
    known counts forward — never a reset to zero; zero is reported
    only when a source itself reports zero. Last-known values persist
    in state under 'github'."""
    records = github_ledger()
    runs = sum(1 for r in records if r.get("kind") == "run")
    cutoff = now - timedelta(minutes=60)
    done_hr = 0
    last_run_status = None
    for r in records:
        if r.get("kind") == "run":
            if r.get("status"):
                last_run_status = r["status"]
            ts = parse_ts(str(r.get("ts") or ""))
            if ts is not None and cutoff <= ts <= now \
                    and r.get("status") == "success":
                done_hr += 1
        elif r.get("kind") == "snapshot":
            if isinstance(r.get("runs"), int):
                runs = max(runs, r["runs"])
            if r.get("last_run_status"):
                last_run_status = r["last_run_status"]
    commits = None
    try:
        proc = subprocess.run(
            [GITHUB_CLI, "call-read-tool", "--account", GITHUB_ACCOUNT_ID,
             "--name", "list_commits", "--arguments-json",
             json.dumps({"owner": GITHUB_OWNER, "repo": GITHUB_REPO,
                         "perPage": 100})],
            capture_output=True, text=True, timeout=90)
        outer = json.loads(proc.stdout)
        commits = len(json.loads(outer["result"]["content"][0]["text"]))
    except (subprocess.SubprocessError, OSError, ValueError, KeyError,
            IndexError, TypeError):
        commits = None
    carried = state.setdefault("github", {})
    if commits is None:
        commits = carried.get("commits")
        if commits is None:
            for r in reversed(records):
                if r.get("kind") == "snapshot" \
                        and isinstance(r.get("commits"), int):
                    commits = r["commits"]
                    break
    else:
        carried["commits"] = commits
    if runs:
        carried["runs"] = max(carried.get("runs") or 0, runs)
    runs = max(runs, carried.get("runs") or 0)
    if last_run_status:
        carried["last_run_status"] = last_run_status
    last_run_status = last_run_status or carried.get("last_run_status")
    return {
        "commits": commits,
        "runs": runs,
        "done_hr": done_hr,
        "last_run_status": last_run_status,
        "reachable": commits is not None,
    }


def github_row(stats):
    """GitHub account row (FORGE). Numbers come from github_stats():
    tasks (set in main) = total Actions runs from the ledger;
    done_hr = successful runs inside the trailing hour; commits and
    the last run's status ride as provenance fields. Live = 1 when
    the connector answered this run."""
    row = resource_row(RESOURCE_DISPLAY["GITHUB"], 0,
                       1 if stats["reachable"] else 0,
                       "WORKING" if stats["reachable"]
                       else "ASSIGNED-QUEUED",
                       stats["done_hr"])
    row["commits"] = stats["commits"]
    row["runs"] = stats["runs"]
    row["last_run_status"] = stats["last_run_status"]
    row["source"] = ("GitHub connector list_commits (commits) + "
                     "agents-panel/github-ledger.jsonl (Actions runs)")
    return row


def main():
    now = datetime.now(timezone.utc)
    report = load_json(AGENT_REPORT)
    board = load_json(BOARD)
    caps = cap_pct_by_seat(report)
    states = board_states(board)

    courier_done = courier_stats(now)
    running = courier_running()
    grok_rows_total, grok_live, grok_done = grok_stats(now, report)
    audit = audit_activity(now)
    grok_live = max(grok_live, audit["Grok"]["live"])
    grok_done += audit["Grok"]["done_hr"]
    rex_done, intake_age, rex_arches, nova_count, pen_provenance = \
        pen_output(now)
    rex_live = 1 if (intake_age is not None and intake_age < 600) else 0

    # All-time tasks counters: seed once, then increment from this run's
    # observations of the same logs that feed done_hr.
    courier_all = courier_totals()
    cf_tasks, cf_done, cf_open = cloudflare_stats(now)
    records = bus_records()
    obs = {
        "phoenix_committed": motion_total(),
        "grok_rows": grok_rows_total,
        "groq_ok": courier_all["GROQ"],
        "cami_ok": courier_all["CAMI"],
        "grok_audit": audit["Grok"]["total"],
        "groq_audit": audit["Groq"]["total"],
        "cami_audit": audit["Cami"]["total"],
        "logan_rows": logan_rows(),
        "nova_filings": nova_count,
        "rex_arches": rex_arches,
        "bus_records": records,
    }
    bus_done = bus_done_hr(records, now)
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            state = load_json(STATE_FILE)
        except (OSError, ValueError):
            state = {}
    if "tasks" not in state:
        state["tasks"] = seed_tasks(obs)
    counts = apply_tasks(state["tasks"], obs)
    # FLARE counts derive directly from the job log each run (the log
    # is the counter), overriding the mark-based machinery.
    if cf_tasks is not None:
        counts["CLOUDFLARE"] = cf_tasks
    # FORGE counts derive directly from the connector + ledger each
    # run (github_stats), overriding the mark-based machinery.
    gh = github_stats(now, state)
    counts["GITHUB"] = gh["runs"]
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)

    def row(name, free, live, done_hr):
        return {
            "name": name,
            "kind": "seat",
            "free": free,
            "live": live,
            "cap_pct": caps.get(name),
            "done_hr": done_hr,
            "state": states.get(name, "UNKNOWN"),
        }

    groq_live = 1 if (running or audit["Groq"]["live"]) else 0
    cami_live = 1 if (running or audit["Cami"]["live"]) else 0
    rows = [
        row("Phoenix", None, phoenix_live(), motion_done_hr(now)),
        row("Rex", REX_CAP - rex_live, rex_live, rex_done),
        row("Grok", GROK_CAP - grok_live, grok_live, grok_done),
        row("Groq", COURIER_CAP - groq_live, groq_live,
            courier_done["GROQ"] + audit["Groq"]["done_hr"]),
        row("Cami", COURIER_CAP - cami_live, cami_live,
            courier_done["CAMI"] + audit["Cami"]["done_hr"]),
        row("Nova", 0, 0, 0),
        row("Logan", 0, 0, 0),
        ubuntu_row(bus_done["UBUNTU"]),
        *model_rows(bus_done),
        github_row(gh),
        cloudflare_row(cf_done, cf_open),
    ]
    for r in rows:
        r["tasks"] = counts[ROW_COUNT_KEY.get(r["name"], r["name"])]
        r["resource"] = RESOURCE_ID[r["name"]]
        r["state"] = display_state(r["state"], r["free"], r["live"])
    rows = merge_live(rows, now)
    if pen_provenance:
        # Carried pen counts are marked on the rows they feed, after
        # the live merge so nothing overwrites the marking: the panel
        # must never show them as fresh-counted.
        for r in rows:
            if r["name"] in ("Rex", "Nova"):
                r["source"] = pen_provenance
                r["counts_note"] = pen_provenance
    doc = {
        "generated_at": now.astimezone(CST).isoformat(timespec="seconds"),
        "rows": rows,
    }
    with open(LOCAL_OUT, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
        fh.write("\n")
    local_hash, remote_hash, ok = push(LOCAL_OUT)
    print(json.dumps(doc, indent=1))
    print(f"push: local sha256 {local_hash}")
    print(f"push: remote sha256 {remote_hash}")
    print("push verified:", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
