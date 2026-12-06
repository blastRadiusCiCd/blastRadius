#!/usr/bin/env python3
"""
daemon_health.py -- log-derived daemon health detection (ymfm).

Built 2026-12-03 (Robb's direction: "could we have determined the daemon
was broken from its logs?" -- yes; this makes it automatic).

For each core daemon, health is DERIVED FROM ITS LOGS, not from process
state (a unit can read "active" while crash-looping or silently stalled):

  freshness      age of the last expected-cadence log line (per-daemon
                 marker + threshold; dispatcher continuity_check = 300s
                 cadence, stale at >600s = 2 missed cycles)
  error pattern  new lines since last check matching failure shapes
                 (PermissionError, Traceback, Permission denied) or, in
                 Shape A logs, a burst of non-Shape-A lines
  restart churn  systemd NRestarts increasing across checks, or the
                 daemon's start marker repeating >=3x in new lines
  process state  cross-check only (ActiveState != active is a signal,
                 never the sole basis for "healthy")

Transitions: healthy -> broken emits ONE Shape A alert line to
daemon-health.log AND writes ONE change manifest (manifests/
manifest-<stamp>-<daemon>.json) for the maintenance actor -- Robb's
reshape 2026-12-03 01:06 CST: "We don't need a watcher, we need a
maintenance actor that can request the needed data from the
Journalist and fix a tool if it's broken." This check NEVER pages:
paging is the maintenance actor's escalation tool, used only when a
repair fails or is outside its repertoire, one page per episode,
from the actor, with its diagnosis attached. Broken -> healthy emits
a Shape A recovery line. No state change = silence.

Runs inside the guardian's 300s cycle (guardian.sh cycle()). State
(last-seen offsets + per-daemon verdict) lives beside this file,
flock-guarded. NO cron.

Modes:
  (none)            one check, live config
  --fixture DIR --now ISO   replay: DIR/fixture.json maps daemon ->
                    {logs:[paths], unit:null}; systemd checks skipped;
                    state + manifests kept in DIR.
  --reset-state     forget offsets/verdicts (next run re-baselines)

Daemons whose logs cannot support freshness derivation (arrival-driven
or silent-when-idle by design) are covered by error-scan + churn +
process cross-check and are NAMED as such in CONFIG notes:
  drive-worker  worker.log logs jobs only; healthy gaps up to ~43h seen
  flare         --watch loop prints nothing while idle; log moves only
                when a job runs or the watcher (re)starts
"""

import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "state.json")
LOCK_PATH = os.path.join(HERE, ".daemon-health.lock")
HEALTH_LOG = os.path.join(HERE, "daemon-health.log")
MANIFEST_DIR = os.path.join(HERE, "manifests")
COMPONENT_INDEX = "/home/blast-radius/workspace/indexes/system/component-index.acl"
WS = "/home/blast-radius/workspace"

ERROR_PATTERNS = ["PermissionError", "Traceback (most recent call last)",
                  "Permission denied", "Errno 13"]
NONSHAPE_BURST = 5          # >= this many non-Shape-A lines in new lines
START_MARKER_CHURN = 3      # >= this many start markers in new lines

# marker: regex a line must match to count as the cadence heartbeat.
# stale_s: None = freshness not derivable from this daemon's logs.
CONFIG = {
    "dispatcher": {
        "unit": "dispatcher.service",
        "logs": [
            {"path": f"{WS}/toolshop/dispatcher/daemon.log", "shape_a": True,
             "marker": r"action=continuity_check", "stale_s": 600},
            {"path": f"{WS}/logs/continuity_monitor/continuity_monitor.log",
             "shape_a": True, "marker": None, "stale_s": None},
        ],
        "start_marker": r"action=watcher_started",
    },
    "journalist": {
        "unit": "journalist.service",
        "logs": [
            {"path": f"{WS}/toolshop/journalist/journalist.log", "shape_a": True,
             "marker": r"action=poll", "stale_s": 300},
        ],
        "start_marker": None,
    },
    "drive-worker": {
        "unit": "drive-worker.service",
        "logs": [
            # plain-format native log (not Shape A); jobs only, no cadence
            {"path": "/home/blast-radius/drive-worker/worker.log",
             "shape_a": False, "marker": None, "stale_s": None},
        ],
        "start_marker": None,
    },
    "flare": {
        "unit": "flare.service",
        "logs": [
            # --watch is silent while idle; no cadence line exists
            {"path": f"{WS}/toolshop/flare/flare-runner.log", "shape_a": True,
             "marker": None, "stale_s": None},
        ],
        "start_marker": r"action=watch .*watching pending queue",
    },
    "graph-writer": {
        "unit": "graph-writer.service",
        "logs": [
            {"path": f"{WS}/toolshop/dispatcher/graph-status-writer-watch.log",
             "shape_a": True, "marker": r"ts=", "stale_s": 300},
            {"path": f"{WS}/toolshop/dispatcher/graph-status-writer.log",
             "shape_a": True, "marker": None, "stale_s": None},
        ],
        "start_marker": None,
    },
    "session-feed": {
        "unit": "session-feed.service",
        "logs": [
            {"path": f"{WS}/logs/session-feed/session-feed.log", "shape_a": True,
             "marker": r"action=cycle", "stale_s": 300},
        ],
        "start_marker": None,
    },
}

TS_RE = re.compile(r"ts=(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.\d+)?Z")
PLAIN_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")


def now_utc():
    return datetime.now(timezone.utc)


def parse_ts(line):
    m = TS_RE.search(line) or PLAIN_TS_RE.match(line)
    if not m:
        return None
    try:
        return datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def shape_a(action, item_id, status, msg, extra=""):
    h = hashlib.sha256(f"daemon_health:{action}:{item_id}".encode()).hexdigest()[:16]
    ts = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    line = (f'ts={ts} hash={h} entity=daemon_health action={action} '
            f'item_id={item_id} status={status} msg="{msg}"{extra}\n')
    with open(HEALTH_LOG, "a") as fh:
        fh.write(line)
    return line


def component_id_for(name):
    """Runtime lookup in the component index of record. Returns the CMP
    ID whose NAME matches, else None. (As of build time the index
    covers the 21 sheet components only; the ymfm daemons have no CMP
    entries -- the manifest records that gap rather than inventing an
    ID, per REFERENCE BY ID: IDs are minted in the index, nowhere else.)
    """
    try:
        for ln in open(COMPONENT_INDEX):
            parts = [p.strip() for p in ln.split("|")]
            if len(parts) >= 2 and parts[0].startswith("CMP:"):
                if parts[1].lower() == name.lower():
                    return parts[0]
    except OSError:
        pass
    return None


def write_manifest(name, cfg, reasons, evidence, now, manifest_dir):
    os.makedirs(manifest_dir, exist_ok=True)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    path = os.path.join(manifest_dir, f"manifest-{stamp}-{name}.json")
    doc = {
        "ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "first_broken_ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "daemon": name,
        "component_id": component_id_for(name),
        "unit": cfg.get("unit"),
        "reasons": reasons,
        "evidence": evidence,
        "note": ("Written by daemon_health.py (log-derived health check, "
                 "guardian cycle). A maintenance actor may be woken on "
                 "this manifest; it requests what it needs from the "
                 "Journalist and repairs the tool. The check itself "
                 "never pages -- paging is the maintenance actor's "
                 "escalation, one per episode, with diagnosis attached."),
    }
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
    return path


def systemd_show(unit, prop):
    env = dict(os.environ, XDG_RUNTIME_DIR="/run/user/1000")
    try:
        out = subprocess.run(
            ["systemctl", "--user", "show", unit, "-p", prop, "--value"],
            capture_output=True, text=True, timeout=15, env=env)
        return out.stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def read_new(path, offset):
    """Return (new_text, new_offset). Handles truncation/rotation by
    resetting to 0 when the file shrank."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return None, offset
    if offset > size:
        offset = 0
    with open(path, "r", errors="replace") as fh:
        fh.seek(offset)
        text = fh.read()
        return text, fh.tell()


def tail_marker_ts(path, marker_re):
    """Baseline helper: last cadence-marker timestamp in the file tail,
    without error-scanning history."""
    try:
        size = os.path.getsize(path)
        with open(path, "r", errors="replace") as fh:
            fh.seek(max(0, size - 2_000_000))
            text = fh.read()
    except OSError:
        return None
    last = None
    for ln in text.splitlines():
        if marker_re and re.search(marker_re, ln):
            ts = parse_ts(ln)
            if ts:
                last = ts
    return last


def check_daemon(name, cfg, state, dst, now, fixture=False):
    """state = global state (log offsets); dst = per-daemon state dict
    (mutated, holds nrestarts). Returns (verdict, reasons, evidence)."""
    reasons = []
    evidence = []
    stale_scale = float(os.environ.get("DAEMON_HEALTH_STALE_SCALE", "1"))
    for log_cfg in cfg["logs"]:
        path = log_cfg["path"]
        key = f"{name}:{path}"
        entry = state["logs"].setdefault(key, {"offset": 0, "baselined": False,
                                               "last_marker_ts": None})
        if not entry["baselined"]:
            if fixture:
                # Replay: the fixture IS the history to judge. Start at
                # offset 0 and scan it all; no EOF baseline.
                entry["baselined"] = True
                entry["offset"] = 0
            else:
                # First sight (live): baseline at EOF. Find last marker
                # ts in the tail for freshness, but do NOT error-scan
                # history.
                mts = tail_marker_ts(path, log_cfg["marker"]) if log_cfg["marker"] else None
                entry["last_marker_ts"] = mts.isoformat() if mts else None
                try:
                    entry["offset"] = os.path.getsize(path)
                except OSError:
                    entry["offset"] = 0
                entry["baselined"] = True
                continue
        text, new_off = read_new(path, entry["offset"])
        if text is None:
            reasons.append(f"log_missing:{os.path.basename(path)}")
            continue
        entry["offset"] = new_off
        lines = text.splitlines()
        ev = {"log": path, "new_lines": len(lines), "error_hits": 0,
              "first_error_sample": None, "non_shape_a_lines": 0,
              "last_marker_ts": entry.get("last_marker_ts")}
        err_hits = [ln for ln in lines
                    if any(p in ln for p in ERROR_PATTERNS)]
        if err_hits:
            ev["error_hits"] = len(err_hits)
            ev["first_error_sample"] = err_hits[0].strip()[:200]
            sample = err_hits[0].strip()[:110]
            reasons.append(f"error_pattern x{len(err_hits)} in "
                           f"{os.path.basename(path)}: {sample}")
        if log_cfg["shape_a"]:
            nonshape = [ln for ln in lines
                        if ln.strip() and not ln.startswith("ts=")]
            ev["non_shape_a_lines"] = len(nonshape)
            if len(nonshape) >= NONSHAPE_BURST:
                reasons.append(f"non_shape_a_burst x{len(nonshape)} in "
                               f"{os.path.basename(path)}")
        if log_cfg["marker"]:
            for ln in lines:
                if re.search(log_cfg["marker"], ln):
                    ts = parse_ts(ln)
                    if ts:
                        entry["last_marker_ts"] = ts.isoformat()
            ev["last_marker_ts"] = entry.get("last_marker_ts")
        evidence.append(ev)
        if cfg.get("start_marker"):
            starts = [ln for ln in lines
                      if re.search(cfg["start_marker"], ln)]
            if len(starts) >= START_MARKER_CHURN:
                reasons.append(f"restart_churn: start marker x{len(starts)} "
                               f"in {os.path.basename(path)}")
    # freshness verdicts (after all logs scanned)
    for log_cfg in cfg["logs"]:
        if not log_cfg["marker"] or not log_cfg["stale_s"]:
            continue
        key = f"{name}:{log_cfg['path']}"
        mts = state["logs"][key].get("last_marker_ts")
        if mts is None:
            reasons.append(f"freshness_unknown:no marker line ever seen in "
                           f"{os.path.basename(log_cfg['path'])}")
            continue
        age = (now - datetime.fromisoformat(mts)).total_seconds()
        if age > log_cfg["stale_s"] * stale_scale:
            reasons.append(f"stale: last {os.path.basename(log_cfg['path'])} "
                           f"cadence line {int(age)}s old "
                           f"(limit {int(log_cfg['stale_s'] * stale_scale)}s)")
    if not fixture and cfg.get("unit"):
        nr = systemd_show(cfg["unit"], "NRestarts")
        prev = dst.get("nrestarts")
        if nr.isdigit():
            if prev is not None and int(nr) > prev:
                reasons.append(f"restart_churn: NRestarts {prev} -> {nr}")
            dst["nrestarts"] = int(nr)
        active = systemd_show(cfg["unit"], "ActiveState")
        if active and active != "active":
            reasons.append(f"process_crosscheck: unit ActiveState={active}")
    return ("broken" if reasons else "healthy"), reasons, evidence


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", metavar="DIR")
    ap.add_argument("--now", metavar="ISO")
    ap.add_argument("--reset-state", action="store_true")
    args = ap.parse_args()

    state_path = STATE_PATH
    manifest_dir = MANIFEST_DIR
    config = CONFIG
    fixture = False
    if args.fixture:
        fixture = True
        globals()["HEALTH_LOG"] = os.path.join(args.fixture, "daemon-health.log")
        state_path = os.path.join(args.fixture, "state.json")
        manifest_dir = os.path.join(args.fixture, "manifests")
        with open(os.path.join(args.fixture, "fixture.json")) as fh:
            fx = json.load(fh)
        config = {}
        for name, fc in fx.items():
            if fc["logs"] and isinstance(fc["logs"][0], dict):
                logs = [{"path": lg["path"],
                         "shape_a": lg.get("shape_a", True),
                         "marker": lg.get("marker"),
                         "stale_s": lg.get("stale_s")} for lg in fc["logs"]]
            else:
                logs = [{"path": p, "shape_a": fc.get("shape_a", True),
                         "marker": fc.get("marker"),
                         "stale_s": fc.get("stale_s")} for p in fc["logs"]]
            config[name] = {"unit": None, "logs": logs,
                            "start_marker": fc.get("start_marker")}
    if args.reset_state and os.path.exists(state_path):
        os.remove(state_path)

    lock_target = LOCK_PATH if not fixture else os.path.join(args.fixture, ".lock")
    lock_fh = open(lock_target, "w")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0  # another check is running; silent

    state = {"logs": {}, "daemons": {}}
    if os.path.exists(state_path):
        try:
            state = json.load(open(state_path))
        except ValueError:
            state = {"logs": {}, "daemons": {}}
    state.setdefault("logs", {})
    state.setdefault("daemons", {})

    now = now_utc()
    if args.now:
        now = datetime.fromisoformat(args.now.replace("Z", "+00:00"))

    results = {}
    for name, cfg in config.items():
        dst = state["daemons"].setdefault(name, {})
        dst.setdefault("state", "healthy")
        verdict, reasons, evidence = check_daemon(name, cfg, state, dst, now,
                                                  fixture=fixture)
        results[name] = (verdict, reasons)
        prev = dst["state"]
        if verdict == "broken" and prev != "broken":
            msg = "; ".join(reasons)[:400]
            mpath = write_manifest(name, cfg, reasons, evidence, now,
                                   manifest_dir)
            shape_a("daemon_broken", name, "alert", msg,
                    extra=f" manifest={mpath}")
            print(f"BROKEN {name}: {msg}")
            print(f"MANIFEST {mpath}")
        elif verdict == "healthy" and prev == "broken":
            shape_a("daemon_recovered", name, "ok", "log-derived health restored")
            print(f"RECOVERED {name}")
        dst["state"] = verdict
        dst["last_check"] = now.isoformat()

    tmp = state_path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(state, fh, indent=1)
    os.replace(tmp, state_path)
    for name, (verdict, reasons) in results.items():
        print(f"{verdict.upper()} {name}" + ("" if not reasons else
              " -- " + "; ".join(reasons)[:200]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
