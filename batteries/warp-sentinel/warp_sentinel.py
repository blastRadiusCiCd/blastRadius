#!/usr/bin/env python3
"""Warp Sentinel — the enforcement mechanism for the warp doctrine.

One run = one pass over the measured stations (ymfm, FLARE, pen). Each station is
judged against ITS OWN safe max (see README.md): warp means the fastest rate
inside that station's own bounds, never past them. A station found idle while its
routable work waits is a defect: the run logs it to the sentinel log and,
for ymfm only, actuates the bounded remedy (restore the configured feed
target) before reporting. Exits 0 always — a failed station read is a verdict
(UNKNOWN), not a crash.

Stdlib only. Paths and knobs can be overridden by environment variables
(WS_DOOR, WS_DRIVE_CLIENT, WS_CALL_LOG, WS_SENTINEL_LOG, WS_LEDGER,
WS_HARVEST_STATUS, WS_FEED_TARGET, WS_NOW, WS_NO_ACTUATE) — the battery
uses these to run the real script against fixtures.
"""
import base64
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta

HOME = os.path.expanduser("~")
WS_DIR = os.path.join(HOME, "workspace")


def _env(name, default):
    return os.environ.get(name, default)


DOOR = _env("WS_DOOR", os.path.join(
    WS_DIR, "agent-system-notes/fleet/ymfm/ymfm-ssh.sh"))
DRIVE_CLIENT = _env("WS_DRIVE_CLIENT", os.path.join(
    WS_DIR, "agent-system-notes/drive-worker-client.py"))
CALL_LOG = _env("WS_CALL_LOG", os.path.join(
    WS_DIR, "toolshop/cloudflare-worker/call-log.jsonl"))
SENTINEL_LOG = _env("WS_SENTINEL_LOG", os.path.join(
    WS_DIR, "agent-system-notes/warp-sentinel-log.md"))
LEDGER_MIRROR = _env("WS_LEDGER", os.path.join(
    WS_DIR, "agent-system-notes/fleet/ymfm/work-ledger.jsonl"))
HARVEST_STATUS = _env("WS_HARVEST_STATUS", os.path.join(
    WS_DIR, "agent-system-notes/fleet/ymfm/harvest/status.json"))
FEED_TARGET = int(_env("WS_FEED_TARGET", "25"))
ACTUATE = _env("WS_NO_ACTUATE", "") != "1"

PEN_INPUT_FOLDER = "1pgYpmRxCLQ5fbz1hwjEC1sy3cAM_nNAH"
PEN_OUTPUT_FOLDER = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"
COURIER_INBOX_FOLDER = "174o_BYg5toOemA9Ly-1hgnwHDzXRcR-6"
COURIER_OUTBOX_FOLDER = "1EG29u2TlM1bufVDpCA_Vq6UGXCthGRrD"
AUDITS_DIR = _env("WS_AUDITS_DIR", os.path.join(
    WS_DIR, "agent-system-notes/audits"))
AGENTS_DATA = _env("WS_AGENTS_DATA", os.path.join(
    WS_DIR, "agent-system-notes/imperatives/agents.json"))
API_WINDOW_H = 6
HELD_SET = {"ARCH-%06d" % n for n in list(range(107, 112)) + [114]}
DISPOSED_SET = {"ARCH-000089", "ARCH-000092", "ARCH-000100", "ARCH-000104"}

STALE_MIN = 20
YMFM_WINDOW_MIN = 60
FLARE_WINDOW_H = 24
PEN_RETURN_WINDOW_H = 3


def parse_ts(value):
    """Parse an ISO timestamp into an aware datetime, or None."""
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    # Trim over-long fractional seconds (PowerShell emits 7 digits).
    m = re.match(r"^(.*\.\d{6})\d+([+-].*)?$", text)
    if m:
        text = m.group(1) + (m.group(2) or "")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt


def get_now():
    fixed = os.environ.get("WS_NOW")
    if fixed:
        dt = parse_ts(fixed)
        if dt is not None:
            return dt
    return datetime.now().astimezone()


# --------------------------------------------------------------------------
# ymfm station
# --------------------------------------------------------------------------

NODE_PROBE = r'''
import glob, json, os
from datetime import datetime, timedelta

BUS = "/mnt/c/Users/cesco/bus"
WINDOW_MIN = 60

def decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if b"\x00" in raw[:400]:
        return raw.decode("utf-16-le", errors="replace")
    return raw.decode("utf-8", errors="replace")

def read_text(path):
    try:
        with open(path, "rb") as f:
            return decode(f.read())
    except Exception:
        return None

def tail_text(path, max_bytes=3000000):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            return decode(f.read())
    except Exception:
        return None

def parse_ts(value):
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        head = text[:26]
        try:
            return datetime.fromisoformat(head + text[26 + (len(text) - len(text.rstrip("0123456789")) - 26):] if False else head)
        except Exception:
            return None

out = {"ok": False}
hb_raw = read_text(os.path.join(BUS, "heartbeat.json"))
hb_ts = None
if hb_raw:
    try:
        hb_ts = json.loads(hb_raw).get("ts")
    except Exception:
        hb_ts = None
out["heartbeat_ts"] = hb_ts

samples_raw = tail_text(os.path.join(BUS, "thermal-samples.jsonl"), 400000)
sample_ts = None
if samples_raw:
    for line in reversed(samples_raw.strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            sample_ts = json.loads(line).get("ts")
            break
        except Exception:
            continue
out["sample_ts"] = sample_ts

ref = parse_ts(sample_ts) or parse_ts(hb_ts)
decisions = []
gate_raw = tail_text(os.path.join(BUS, "gate-decisions.jsonl"))
if gate_raw and ref is not None:
    start = ref - timedelta(minutes=WINDOW_MIN + 5)
    for line in gate_raw.strip().splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        ts = parse_ts(rec.get("ts"))
        if ts is None or ts < start or ts > ref + timedelta(minutes=5):
            continue
        decisions.append({
            "ts": rec.get("ts"),
            "decision": rec.get("decision"),
            "reason": rec.get("reason"),
            "queue_depth": rec.get("queue_depth"),
            "heavy_lock": rec.get("heavy_lock"),
        })
out["decisions"] = decisions

def count_dir(path):
    try:
        return len(os.listdir(path))
    except Exception:
        return None

out["inbox"] = count_dir(os.path.join(BUS, "inbox"))
out["doing"] = count_dir(os.path.join(BUS, "doing"))

completed = 0
if ref is not None:
    start = ref - timedelta(minutes=WINDOW_MIN)
    try:
        entries = list(os.scandir(os.path.join(BUS, "outbox")))
    except Exception:
        entries = []
    for entry in entries:
        try:
            if entry.stat().st_mtime < (start - timedelta(minutes=10)).timestamp():
                continue
        except Exception:
            continue
        ack_raw = read_text(os.path.join(entry.path, "ack.json"))
        if not ack_raw:
            continue
        try:
            ack = json.loads(ack_raw)
        except Exception:
            continue
        ts = parse_ts(ack.get("ack_ts") or ack.get("done_ts") or ack.get("ts"))
        if ts is not None and start <= ts <= ref + timedelta(minutes=5):
            completed += 1
out["completed_60m"] = completed

# Corpus remaining, computed the same way the feed pool counts chunks.
corpus_dir = "/mnt/c/Users/cesco/laptop-kit/corpus"
total_chunks = 0
try:
    files = sorted(glob.glob(corpus_dir + "/**/*.md", recursive=True) +
                   glob.glob(corpus_dir + "/**/*.txt", recursive=True))
    for path in files:
        try:
            txt = open(path, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for i in range(0, len(txt), 350):
            if len(txt[i:i + 350].strip()) > 80:
                total_chunks += 1
except Exception:
    files = []
offset = 0
try:
    state = json.load(open(os.path.expanduser("~/bus-tools/feed-state.json")))
    offset = int(state.get("offset", 0))
except Exception:
    pass
out["corpus_chunks_total"] = total_chunks
out["corpus_chunks_remaining"] = max(0, total_chunks - offset // 350)
out["ok"] = hb_ts is not None or sample_ts is not None
print(json.dumps(out))
'''


def run_door(command, timeout=150):
    proc = subprocess.run([DOOR, command], capture_output=True, text=True,
                          timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError("door exit %d: %s" % (
            proc.returncode, (proc.stderr or proc.stdout or "")[:200]))
    return proc.stdout


def ymfm_from_door():
    payload = base64.b64encode(NODE_PROBE.encode("utf-8")).decode("ascii")
    out = run_door("echo %s | base64 -d | python3 -" % payload)
    for line in reversed(out.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            return json.loads(line)
    raise RuntimeError("probe returned no JSON")


def ymfm_from_mirror(now):
    """Fallback when the door is down: local ledger mirror + harvest status."""
    data = {"source": "mirror", "decisions": [], "inbox": None, "doing": None,
            "corpus_chunks_remaining": None}
    status = None
    try:
        with open(HARVEST_STATUS, encoding="utf-8") as f:
            status = json.load(f)
    except Exception:
        status = None
    hb_ts = None
    if status:
        raw = status.get("bus_heartbeat_raw") or ""
        m = re.search(r'"ts":\s*"([^"]+)"', raw)
        if m:
            hb_ts = m.group(1)
        data["packages_total"] = status.get("packages_total")
    data["heartbeat_ts"] = hb_ts
    data["sample_ts"] = hb_ts
    completed = 0
    start = now - timedelta(minutes=YMFM_WINDOW_MIN)
    try:
        with open(LEDGER_MIRROR, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                ts = parse_ts(rec.get("ack_ts"))
                if ts is not None and start <= ts <= now:
                    completed += 1
    except Exception:
        pass
    data["completed_60m"] = completed
    data["ok"] = hb_ts is not None
    return data


def judge_ymfm(data, now):
    """Return (verdict, evidence dict). Pure function of the probe data."""
    ev = {"source": data.get("source", "door")}
    hb = parse_ts(data.get("heartbeat_ts"))
    sample = parse_ts(data.get("sample_ts"))
    ev["heartbeat_age_min"] = (
        round((now - hb).total_seconds() / 60, 1) if hb else None)
    ev["sample_age_min"] = (
        round((now - sample).total_seconds() / 60, 1) if sample else None)
    if hb is None or sample is None or ev["heartbeat_age_min"] > STALE_MIN \
            or ev["sample_age_min"] > STALE_MIN:
        ev["note"] = "heartbeat or thermal samples stale (>%d min) or unreadable" % STALE_MIN
        return "UNKNOWN", ev

    decisions = data.get("decisions") or []
    total = len(decisions)
    defers = [d for d in decisions
              if str(d.get("decision", "")).startswith("defer")]
    busy = [d for d in decisions if d.get("heavy_lock")]
    idle_samples = [d for d in decisions
                    if (d.get("queue_depth") or 0) > 0
                    and not d.get("heavy_lock")
                    and not str(d.get("decision", "")).startswith("admit")]
    thermal_defers = [d for d in defers
                      if "hot" in str(d.get("decision", ""))
                      or str(d.get("reason", "")) in ("hysteresis", "hot")]
    ev["completed_60m"] = data.get("completed_60m")
    ev["decisions_60m"] = total
    ev["deferral_share"] = round(len(defers) / total, 2) if total else None
    ev["idle_samples"] = len(idle_samples)
    ev["inbox"] = data.get("inbox")
    ev["doing"] = data.get("doing")
    ev["corpus_chunks_remaining"] = data.get("corpus_chunks_remaining")

    completed = data.get("completed_60m") or 0
    waiting = (data.get("inbox") or 0) > 0 or any(
        (d.get("queue_depth") or 0) > 0 for d in decisions)
    gate_bound = total > 0 and len(defers) / total >= 0.8 \
        and len(thermal_defers) >= 0.8 * max(1, len(defers))

    if completed > 0 or busy:
        ev["note"] = "packages completing / heavy slots busy in window"
        return "WORKING", ev
    if not waiting:
        ev["note"] = "inbox empty and no queue depth in window"
        return "NO-WORK-WAITING", ev
    if gate_bound:
        ev["note"] = ("work waits but the gate is holding it at the station's "
                      "safe max (thermal deferrals dominate) — warp is the "
                      "fastest rate inside the gate envelope, not past it")
        return "WORKING", ev
    ev["note"] = "work waiting, no completions, no busy slots, not gate-bound"
    return "IDLE-WHILE-WAITING", ev


def station_ymfm(now, actions):
    try:
        data = ymfm_from_door()
        data["source"] = "door"
    except Exception as door_err:
        try:
            data = ymfm_from_mirror(now)
            data["door_error"] = str(door_err)[:160]
        except Exception as mirror_err:
            return "UNKNOWN", {"source": "none",
                               "note": "door failed (%s); mirror failed (%s)"
                                       % (str(door_err)[:120],
                                          str(mirror_err)[:120])}
    verdict, ev = judge_ymfm(data, now)
    ev["starved"] = False
    if verdict == "IDLE-WHILE-WAITING":
        inbox = data.get("inbox")
        remaining = data.get("corpus_chunks_remaining")
        if inbox is not None and inbox < FEED_TARGET and remaining:
            ev["starved"] = True
            if ACTUATE:
                try:
                    out = run_door(
                        "python3 ~/bus-tools/feed-pool.py --topup %d"
                        % FEED_TARGET, timeout=180)
                    ev["action"] = "feed top-up to %d: %s" % (
                        FEED_TARGET, " ".join(out.strip().splitlines())[:160])
                    actions.append(("ymfm", ev["action"]))
                except Exception as act_err:
                    ev["action"] = "feed top-up FAILED: %s" % str(act_err)[:160]
            else:
                ev["action"] = "actuation disabled (WS_NO_ACTUATE)"
        elif inbox is not None and inbox >= FEED_TARGET:
            ev["action"] = ("none — inbox at/above the configured feed "
                            "target (%d); the stall is downstream of the "
                            "feed and no bounded actuation exists" % FEED_TARGET)
        else:
            ev["action"] = ("none — staged corpus exhausted or unreadable; "
                            "restocking is a build task, not a sentinel act")
    return verdict, ev


# --------------------------------------------------------------------------
# FLARE station
# --------------------------------------------------------------------------

def station_flare(now, ymfm_verdict):
    ev = {}
    try:
        with open(CALL_LOG, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except Exception as err:
        return "UNKNOWN", {"note": "call log unreadable: %s" % str(err)[:140]}
    start = now - timedelta(hours=FLARE_WINDOW_H)
    prod_jobs = 0
    prod_records = 0
    for line in lines:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if rec.get("source") != "prod":
            continue
        ts = parse_ts(rec.get("ts"))
        if ts is None or not (start <= ts <= now):
            continue
        prod_records += 1
        if rec.get("phase") in ("started", None):
            prod_jobs += 1
    ev["prod_jobs_24h"] = prod_jobs
    ev["prod_records_24h"] = prod_records
    ev["safe_max"] = "platform rate limits; 256 KB request bound"
    if prod_jobs > 0:
        ev["note"] = "production jobs flowed through the worker in 24h"
        return "WORKING", ev
    if ymfm_verdict in ("WORKING", "IDLE-WHILE-WAITING"):
        ev["note"] = ("0 prod calls in 24h while node pipelines are active — "
                      "nothing is routed through FLARE; no standalone "
                      "actuation exists (a caller must be wired), log+report only")
        return "IDLE-WHILE-WAITING", ev
    ev["note"] = "0 prod calls in 24h and the fleet is quiet"
    return "NO-WORK-WAITING", ev


# --------------------------------------------------------------------------
# Pen station (report-only)
# --------------------------------------------------------------------------

def drive_list(folder):
    proc = subprocess.run(
        [sys.executable, DRIVE_CLIENT, "list", "--folder", folder],
        capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError("drive list exit %d: %s" % (
            proc.returncode, (proc.stderr or "")[:160]))
    data = json.loads(proc.stdout)
    if isinstance(data, dict):
        return data.get("files") or data.get("items") or []
    return data


def station_pen(now):
    ev = {"safe_max": "drain bounded by Robb's presence and budget — REPORT-ONLY"}
    try:
        inputs = drive_list(PEN_INPUT_FOLDER)
        outputs = drive_list(PEN_OUTPUT_FOLDER)
    except Exception as err:
        return "UNKNOWN", dict(ev, note="Drive read failed: %s" % str(err)[:160])
    in_ids = set()
    for item in inputs:
        m = re.match(r"(ARCH-\d{6})-PACKAGE", item.get("Name", ""))
        if m:
            in_ids.add(m.group(1))
    returned = set()
    recent_returns = 0
    start = now - timedelta(hours=PEN_RETURN_WINDOW_H)
    for item in outputs:
        name = item.get("Name", "")
        m = re.match(r"(ARCH-\d{6})-", name)
        if not m:
            continue
        if any(tag in name for tag in ("RESULT", "RETURN", "NOTE")):
            returned.add(m.group(1))
            ts = parse_ts(item.get("ModTime"))
            if ts is not None and start <= ts <= now:
                recent_returns += 1
    waiting = sorted(in_ids - returned - HELD_SET - DISPOSED_SET)
    ev["input_packages"] = len(in_ids)
    ev["waiting"] = len(waiting)
    ev["waiting_ids"] = waiting[:12]
    ev["returns_3h"] = recent_returns
    if not waiting:
        ev["note"] = "no unreturned, unheld packages in the pen"
        return "NO-WORK-WAITING", ev
    if recent_returns > 0:
        ev["note"] = "returns landed in the trailing 3h — drain in motion"
        return "WORKING", ev
    ev["note"] = ("packages waiting with no returns in 3h; drain needs Rex "
                  "or the staged runner, both Robb-gated — REPORT-ONLY")
    return "IDLE-WHILE-WAITING", ev


# --------------------------------------------------------------------------
# API / checker stations: grok, Groq, cami (all REPORT-ONLY — dispatch to them
# is the wiring design's job; the sentinel measures and names, never sends)
# --------------------------------------------------------------------------

def newest_file_ts(directory, patterns):
    """Newest mtime among files matching any glob pattern, or None."""
    import glob as glob_mod
    newest = None
    for pattern in patterns:
        for path in glob_mod.glob(os.path.join(directory, pattern)):
            try:
                ts = datetime.fromtimestamp(
                    os.path.getmtime(path)).astimezone()
            except Exception:
                continue
            if newest is None or ts > newest:
                newest = ts
    return newest


def audit_loop_waiting():
    """Mechanical test for unexecuted audit-loop work: round findings exist
    on disk while the test registry still has no seeded test rows.
    Returns (waiting: bool, detail: str)."""
    findings = os.path.join(AUDITS_DIR, "grok-round1-findings.txt")
    if not os.path.exists(findings):
        return False, "no round findings on file"
    registry = os.path.join(AUDITS_DIR, "test-registry.md")
    seeded = 0
    try:
        with open(registry, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line.startswith("|") and re.search(r"\|\s*[A-Z]+-\d", line):
                    seeded += 1
    except Exception:
        pass
    if seeded == 0:
        return True, ("audit-remediation round 1 findings on file since "
                      "2026-11-28 18:37 CST; test registry still unseeded "
                      "(0 tests); remediation unexecuted")
    return False, "test registry seeded (%d tests)" % seeded


def grok_cap_pct():
    """grok's CAP% from the dashboards' agents data, when readable."""
    try:
        with open(AGENTS_DATA, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None
    rows = data.get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return None
    for row in rows:
        if not isinstance(row, dict):
            continue
        label = " ".join(str(v) for v in row.values()
                         if isinstance(v, str)).lower()
        if "grok" in label:
            cap = row.get("cap_pct")
            return cap if isinstance(cap, (int, float)) else None
    return None


def courier_state(token):
    """(waiting_count, newest_result_ts) for FOR-<token> courier packets."""
    inbox = drive_list(COURIER_INBOX_FOLDER)
    outbox = drive_list(COURIER_OUTBOX_FOLDER)
    wanted = []
    for item in inbox:
        name = item.get("Name", "")
        if name.startswith("FOR-%s__" % token):
            wanted.append(name[len("FOR-%s__" % token):])
    results = {}
    newest = None
    for item in outbox:
        name = item.get("Name", "")
        if name.startswith("RESULT__FOR-%s__" % token):
            job = name[len("RESULT__FOR-%s__" % token):]
            results[job] = item
            ts = parse_ts(item.get("ModTime"))
            if ts is not None and (newest is None or ts > newest):
                newest = ts
    waiting = [job for job in wanted if job not in results]
    return len(waiting), newest


def judge_api_station(now, last_activity, waiting, waiting_detail, ev):
    ev["work_waiting"] = waiting_detail if waiting else "none"
    if last_activity is not None:
        ev["last_activity_age_h"] = round(
            (now - last_activity).total_seconds() / 3600, 1)
    else:
        ev["last_activity_age_h"] = None
    if not waiting:
        ev["note"] = "no routable checking/audit work waiting — REPORT-ONLY station"
        return "NO-WORK-WAITING", ev
    if last_activity is not None and \
            (now - last_activity) <= timedelta(hours=API_WINDOW_H):
        ev["note"] = "activity inside 6h with work waiting — REPORT-ONLY station"
        return "WORKING", ev
    ev["note"] = ("routable work waiting and no station activity in the "
                  "trailing 6h — REPORT-ONLY: dispatch belongs to the "
                  "wiring design, not the sentinel")
    return "IDLE-WHILE-WAITING", ev


def station_grok(now):
    ev = {"safe_max": ("monthly budget cap 100 USD with projection pacing "
                       "(projected month-end <= cap) — spend hard toward "
                       "the cap, never past it")}
    if not os.path.isdir(AUDITS_DIR):
        return "UNKNOWN", dict(ev, note="audits dir unreadable: %s" % AUDITS_DIR)
    last = newest_file_ts(AUDITS_DIR, ["grok-*"])
    waiting, detail = audit_loop_waiting()
    cap = grok_cap_pct()
    ev["cap_pct"] = cap
    # Projection pacing: project the month-end spend from the share of the
    # calendar month elapsed. Landing far under the cap while oversight
    # work waits is this station's idle condition.
    pace_low = False
    if cap is not None:
        import calendar as cal_mod
        days_in_month = cal_mod.monthrange(now.year, now.month)[1]
        elapsed = (now.day - 1 + (now.hour + now.minute / 60) / 24) \
            / days_in_month
        if elapsed >= 0.03:
            projected = cap / elapsed
            ev["projected_month_end_pct"] = round(projected, 1)
            pace_low = projected < 50.0
    ev["pace_below_projection"] = pace_low if cap is not None else None
    if not waiting:
        ev["work_waiting"] = "none"
        ev["note"] = "no routable oversight work waiting — REPORT-ONLY station"
        return "NO-WORK-WAITING", ev
    ev["work_waiting"] = "audit-loop oversight: " + detail
    if last is not None:
        ev["last_activity_age_h"] = round(
            (now - last).total_seconds() / 3600, 1)
    stale = last is None or (now - last) > timedelta(hours=API_WINDOW_H)
    if stale or pace_low:
        reasons = []
        if stale:
            reasons.append("no station activity in the trailing 6h")
        if pace_low:
            reasons.append(
                "spend pace far below the projection needed to reach the "
                "cap (cap %.1f%% used, projected month-end %.1f%%)"
                % (cap, ev.get("projected_month_end_pct", -1)))
        ev["note"] = ("oversight work waiting and " + "; ".join(reasons) +
                      " — REPORT-ONLY: dispatch belongs to the wiring "
                      "design, not the sentinel")
        return "IDLE-WHILE-WAITING", ev
    ev["note"] = "activity inside 6h with work waiting — REPORT-ONLY station"
    return "WORKING", ev


def station_groq(now):
    ev = {"safe_max": "provider rate limits; courier cadence"}
    if not os.path.isdir(AUDITS_DIR):
        return "UNKNOWN", dict(ev, note="audits dir unreadable: %s" % AUDITS_DIR)
    last = newest_file_ts(AUDITS_DIR, ["groq-*", "*-groq-*"])
    waiting_bits = []
    loop_waiting, detail = audit_loop_waiting()
    if loop_waiting:
        waiting_bits.append("audit-loop pre-verify: " + detail)
    try:
        c_wait, c_last = courier_state("GROQ")
        if c_wait:
            waiting_bits.append("%d courier packet(s) awaiting a Groq result"
                                % c_wait)
        if c_last is not None and (last is None or c_last > last):
            last = c_last
    except Exception as err:
        ev["courier_error"] = str(err)[:120]
    return judge_api_station(now, last, bool(waiting_bits),
                          "; ".join(waiting_bits), ev)


def station_cami(now):
    ev = {"safe_max": "provider rate limits; courier cadence"}
    if not os.path.isdir(AUDITS_DIR):
        return "UNKNOWN", dict(ev, note="audits dir unreadable: %s" % AUDITS_DIR)
    last = newest_file_ts(AUDITS_DIR, ["cami-*", "*-cami-*"])
    waiting_bits = []
    loop_waiting, detail = audit_loop_waiting()
    if loop_waiting:
        waiting_bits.append("audit-loop verification: " + detail)
    try:
        c_wait, c_last = courier_state("CAMI")
        if c_wait:
            waiting_bits.append("%d courier packet(s) awaiting a cami result"
                                % c_wait)
        if c_last is not None and (last is None or c_last > last):
            last = c_last
    except Exception as err:
        ev["courier_error"] = str(err)[:120]
    return judge_api_station(now, last, bool(waiting_bits),
                          "; ".join(waiting_bits), ev)


# --------------------------------------------------------------------------
# Run
# --------------------------------------------------------------------------

def append_defect_log(now, station, verdict, ev, action_text):
    lines = ["", "## %s — DEFECT: %s %s" % (
        now.strftime("%Y-%m-%d %H:%M %Z"), station, verdict)]
    lines.append("- window: trailing %s" % (
        "60 min" if station == "ymfm" else
        "24 h" if station == "flare" else
        "6 h activity / audit-loop + courier state"
        if station in ("grok", "groq", "cami") else
        "3 h returns / full queue"))
    ev_bits = ["%s=%s" % (k, v) for k, v in ev.items()
               if k not in ("waiting_ids",) and v is not None]
    lines.append("- evidence: %s" % "; ".join(ev_bits))
    if ev.get("waiting_ids"):
        lines.append("- waiting (first 12): %s" % ", ".join(ev["waiting_ids"]))
    lines.append("- corrective action: %s" % (action_text or "logged; no bounded actuation available"))
    try:
        with open(SENTINEL_LOG, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass


def fmt_ev(ev):
    keys = [k for k in ("completed_60m", "deferral_share", "idle_samples",
                        "inbox", "doing", "prod_jobs_24h", "waiting",
                        "returns_3h", "input_packages", "heartbeat_age_min",
                        "last_activity_age_h", "cap_pct")
            if ev.get(k) is not None]
    return " ".join("%s=%s" % (k, ev[k]) for k in keys)


def main():
    now = get_now()
    actions = []
    results = {}

    try:
        results["ymfm"] = station_ymfm(now, actions)
    except Exception as err:  # a failed station read is a verdict, not a crash
        results["ymfm"] = ("UNKNOWN", {"note": "station error: %s" % str(err)[:160]})
    try:
        results["flare"] = station_flare(now, results["ymfm"][0])
    except Exception as err:
        results["flare"] = ("UNKNOWN", {"note": "station error: %s" % str(err)[:160]})
    try:
        results["pen"] = station_pen(now)
    except Exception as err:
        results["pen"] = ("UNKNOWN", {"note": "station error: %s" % str(err)[:160]})
    for station, fn in (("grok", station_grok), ("groq", station_groq),
                     ("cami", station_cami)):
        try:
            results[station] = fn(now)
        except Exception as err:
            results[station] = ("UNKNOWN",
                             {"note": "station error: %s" % str(err)[:160]})

    print("WARP SENTINEL — %s" % now.strftime("%Y-%m-%d %H:%M %Z"))
    print("%-6s %-18s %s" % ("station", "verdict", "evidence"))
    alerts = []
    for station in ("ymfm", "flare", "pen", "grok", "groq", "cami"):
        verdict, ev = results[station]
        line = "%-6s %-18s %s" % (station, verdict, fmt_ev(ev))
        if ev.get("note"):
            line += " | " + str(ev["note"])
        if ev.get("action"):
            line += " | action: " + str(ev["action"])
        print(line)
        if verdict == "IDLE-WHILE-WAITING" or ev.get("action"):
            action_text = ev.get("action")
            append_defect_log(now, station, verdict, ev, action_text)
            alerts.append("%s %s (%s)%s" % (
                station, verdict, fmt_ev(ev),
                "; action: " + action_text if action_text else ""))
    if alerts:
        print("SENTINEL_RESULT: ALERT — " + " ;; ".join(alerts))
    else:
        print("SENTINEL_RESULT: QUIET")
    return 0


if __name__ == "__main__":
    sys.exit(main())
