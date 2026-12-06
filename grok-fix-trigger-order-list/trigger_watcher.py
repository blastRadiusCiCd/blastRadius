#!/usr/bin/env python3
"""trigger_watcher.py — unified trigger substrate (review verdict a012cba1, 2026-12-03).

One small state-change watcher for the deterministic toolshop tools.
NO CRON, NO DAEMON, NO SLEEP LOOP, NO AGENT BODY. The watcher is a single
command; something else invokes it (the kick-runner coordinator pattern —
see README.md). Each invocation:

  1. takes an flock (a concurrent invocation is a silent no-op),
  2. evaluates the declarative trigger table (triggers.json): per tool,
     files_changed fingerprints (mtime+size+sha256 over the declared set)
     and state_age conditions (evaluated on THIS event, per the verdict),
  3. for each enabled tool with a matched trigger, runs that tool's ONE
     deterministic command (or, with --dry-run, only logs WOULD-FIRE),
  4. logs every firing / not-firing decision as a Shape A JSON line to
     state/trigger-watcher.log.jsonl,
  5. refreshes state/heartbeat.json (the watchdog's liveness input),
  6. when a firing's tool reports CHANGE, writes a change-manifest file
     under manifests/ — the surface an agent can be woken on. The watcher
     itself never calls an agent.

Contract (watch-tools pattern): silent on no-op (no stdout). On a firing,
stdout carries one verdict line per fired tool starting with "CHANGE:"
(or "DRY-RUN WOULD-FIRE:") so a coordinator trigger regex can match it.
Exit 0 on success (incl. lock-held / nothing matched), 2 on a malformed
trigger table (fail loud, run nothing).

    trigger_watcher.py run [--dry-run] [--table PATH] [--state-dir PATH]
    trigger_watcher.py watchdog [--max-age-min N] [--state-dir PATH]

The watchdog subcommand is the single liveness check for the watcher
itself: silent + exit 0 while the heartbeat is fresh; prints one ALARM
line + exit 1 when the heartbeat is missing or stale.
Backoff refinement (G-19): state records last_timeout/backoff_until per tool. While backoff_until_epoch > now the tool is skipped at top of loop (no evaluate, no run, baselines untouched). Timeout branch records refreshed backoff (default 2x timeout_seconds); successful run clears the entry. Preserves no-baseline-advance on timeout.

Order key (G-20): triggers.json may carry a top-level "order" array. ordered_tool_names() places listed tools first (strings only, present in table, deduplicated, unknowns skipped), then any remainder in sorted order. Missing or non-list order falls back to sorted(tools) exactly as production today.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_TABLE = TOOL_DIR / "triggers.json"
DEFAULT_STATE_DIR = TOOL_DIR / "state"
MANIFEST_DIR = TOOL_DIR / "manifests"
DIR_FILE_CAP = 4000  # bound fingerprint cost per directory source
# Timeouts are PER-TOOL, from the table's timeout_seconds: heavy tools
# (pipeline consumer/feeder/sweep) keep their full table timeouts.
# The known-hung tool (maintenance-inbox) carries a tight 120 s table
# timeout instead (review-swarm consensus, 2026-12-05): a healthy
# inbox scan finishes in seconds, so 120 s is ample headroom for a
# healthy run, and a hung scan is killed and skipped after 120 s
# instead of starving every tool that sorts after it (the pre-fix
# table value was 900 s, and the timeout exception was uncaught, so
# passes never completed at all).


def ordered_tool_names(table, tools):
    """Honor optional top-level "order" key or fall back to sorted order.

    If "order" is a list, uses its string entries (in order, deduplicated,
    only those present in tools; unknowns and non-strings skipped). Then
    any remaining tools in sorted order. Missing or non-list order yields
    exactly sorted(tools)."""
    order = table.get("order")
    if not isinstance(order, list):
        return sorted(tools)
    seen = set()
    result = []
    for name in order:
        if isinstance(name, str) and name in tools and name not in seen:
            result.append(name)
            seen.add(name)
    for name in sorted(tools):
        if name not in seen:
            result.append(name)
    return result


def now_iso(ts=None):
    dt = datetime.datetime.fromtimestamp(ts).astimezone() if ts else \
        datetime.datetime.now().astimezone()
    return dt.isoformat(timespec="seconds")


def expand(p):
    return Path(os.path.expanduser(p))


def fingerprint_path(p):
    """(exists, fingerprint) for one declared source (file or dir)."""
    p = expand(p)
    h = hashlib.sha256()
    if p.is_dir():
        entries = []
        for root, dirs, files in os.walk(p):
            dirs.sort()
            for name in sorted(files):
                fp = Path(root) / name
                try:
                    st = fp.stat()
                    entries.append(f"{fp}|{st.st_mtime_ns}|{st.st_size}")
                except OSError:
                    entries.append(f"{fp}|MISSING")
                if len(entries) >= DIR_FILE_CAP:
                    break
            if len(entries) >= DIR_FILE_CAP:
                break
        for e in entries:
            h.update((e + "\n").encode())
        return True, h.hexdigest()
    if p.is_file():
        try:
            st = p.stat()
            h.update(f"{p}|{st.st_mtime_ns}|{st.st_size}\n".encode())
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            return True, h.hexdigest()
        except OSError:
            return False, None
    return False, None


def fingerprint_set(paths):
    parts, missing = {}, []
    for raw in paths:
        exists, fp = fingerprint_path(raw)
        if exists:
            parts[raw] = fp
        else:
            missing.append(raw)
    h = hashlib.sha256()
    for raw in sorted(parts):
        h.update(f"{raw}={parts[raw]}\n".encode())
    for raw in sorted(missing):
        h.update(f"{raw}=MISSING\n".encode())
    return h.hexdigest(), missing


class Watcher:
    def __init__(self, table_path, state_dir, dry_run=False):
        self.table_path = Path(table_path)
        self.state_dir = Path(state_dir)
        self.dry_run = dry_run
        self.state_path = self.state_dir / "watcher-state.json"
        self.log_path = self.state_dir / "trigger-watcher.log.jsonl"
        self.heartbeat_path = self.state_dir / "heartbeat.json"
        self._lock_fh = None

    # -- plumbing ---------------------------------------------------------
    def acquire_lock(self):
        self.state_dir.mkdir(parents=True, exist_ok=True)
        fh = open(self.state_dir / "watcher.lock", "w")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self._lock_fh = fh
        return True

    def log(self, event, **fields):
        rec = {"ts": now_iso(), "tool": "trigger-watcher", "event": event}
        rec.update(fields)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")

    def load_state(self):
        try:
            return json.loads(self.state_path.read_text())
        except Exception:
            return {}

    def save_state(self, state):
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
        tmp.replace(self.state_path)

    def heartbeat(self, mode):
        self.heartbeat_path.write_text(json.dumps(
            {"ts": now_iso(), "epoch": datetime.datetime.now().timestamp(),
             "mode": mode}, indent=1, sort_keys=True))

    # -- trigger evaluation ----------------------------------------------
    def evaluate(self, tool_cfg, stored):
        """Returns (matched: list of reason strings, new_baselines: dict)."""
        matched, baselines = [], {}
        for trig in tool_cfg.get("triggers", []):
            tid = trig.get("id", "?")
            ttype = trig.get("type")
            if ttype == "files_changed":
                fp, missing = fingerprint_set(trig.get("paths", []))
                baselines[tid] = fp
                prev = stored.get(tid)
                if prev is None:
                    self.log("baseline_seeded", trigger=tid,
                             fingerprint=fp[:12],
                             missing_sources=missing)
                elif prev != fp:
                    matched.append(
                        f"{tid}: source fingerprint changed "
                        f"{prev[:12]} -> {fp[:12]}")
            elif ttype == "state_age":
                target = expand(trig["path"])
                try:
                    age_h = (datetime.datetime.now().timestamp()
                             - target.stat().st_mtime) / 3600.0
                except OSError:
                    matched.append(f"{tid}: {trig['path']} MISSING")
                    continue
                baselines[tid] = round(age_h, 3)
                if age_h > float(trig["max_age_hours"]):
                    matched.append(
                        f"{tid}: {trig['path']} age {age_h:.1f}h > "
                        f"{trig['max_age_hours']}h threshold")
            else:
                raise ValueError(f"unknown trigger type {ttype!r} ({tid})")
        return matched, baselines

    def tool_timeout(self, cfg):
        return int(cfg.get("timeout_seconds", 600))

    def backoff_window(self, cfg):
        bs = cfg.get("backoff_seconds")
        if isinstance(bs, int) and bs > 0:
            return bs
        return 2 * self.tool_timeout(cfg)

    def run_tool(self, name, cfg):
        """Run one tool; returns (exit_code, first_line, out, timed_out).

        The tool runs in its own session so that on timeout the whole
        process group can be killed — a child that forks grandchildren
        holding the output pipes open must not hang the watcher past
        the timeout (the maintenance-inbox --scan-inbox hang). The
        timeout is the tool's own table timeout_seconds.
        """
        argv = [os.path.expanduser(a) for a in cfg["command"]]
        timeout = self.tool_timeout(cfg)
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True,
                                cwd=os.path.expanduser("~"),
                                start_new_session=True)
        try:
            out_s, err_s = proc.communicate(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except OSError:
                proc.kill()
            try:
                out_s, err_s = proc.communicate(timeout=5)
            except (OSError, subprocess.TimeoutExpired,
                    subprocess.SubprocessError):
                out_s, err_s = "", ""
            timed_out = True
        out = (out_s or "") + (err_s or "")
        first = next((ln.strip() for ln in out.splitlines() if ln.strip()),
                     "")
        if timed_out:
            first = (f"TIMEOUT after {timeout}s "
                     f"(killed by trigger-watcher)")
        return (None if timed_out else proc.returncode), first, \
            out.strip()[:2000], timed_out

    def write_manifest(self, name, cfg, reasons, verdict_line):
        MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().astimezone().strftime(
            "%Y%m%dT%H%M%S%z")
        path = MANIFEST_DIR / f"manifest-{stamp}-{name}.json"
        doc = {
            "ts": now_iso(), "tool": name, "reasons": reasons,
            "tool_verdict": verdict_line,
            "judgment_item": cfg.get("judgment_on_change"),
            "note": "Written by trigger_watcher.py. An agent may be woken "
                    "on this manifest; the watcher never calls an agent.",
        }
        path.write_text(json.dumps(doc, indent=1, sort_keys=True))
        return str(path)

    # -- main pass ---------------------------------------------------------
    def run(self):
        try:
            table = json.loads(self.table_path.read_text())
            tools = table["tools"]
        except (OSError, ValueError, KeyError) as exc:
            print(f"trigger_watcher: cannot load table "
                  f"{self.table_path}: {exc}", file=sys.stderr)
            return 2
        if not self.acquire_lock():
            return 0  # lock held: silent no-op
        state = self.load_state()
        stored_all = state.setdefault("baselines", {})
        state.setdefault("timeouts", {})
        verdicts = []
        for name in ordered_tool_names(table, tools):
            cfg = tools[name]
            stored = stored_all.setdefault(name, {})
            timeouts = state["timeouts"]
            if name in timeouts:
                entry = timeouts[name]
                if entry.get("backoff_until_epoch", 0) > datetime.datetime.now().timestamp():
                    self.log("skip_backoff", tool_name=name, last_timeout=entry.get("last_timeout"),
                             backoff_until=entry.get("backoff_until"),
                             consecutive_timeouts=entry.get("consecutive_timeouts", 0))
                    continue
            try:
                matched, baselines = self.evaluate(cfg, stored)
            except ValueError as exc:
                # Per-tool containment (review-swarm, 2026-12-05): a
                # malformed trigger on ONE tool must not abort the
                # pass for every tool after it. Log, save, continue;
                # this tool's baselines are not advanced.
                self.log("tool_error", tool_name=name, error=str(exc))
                self.save_state(state)
                continue
            if not cfg.get("enabled", False):
                # Disabled tools do NOT advance baselines: changes that
                # accumulate while disabled fire once when re-enabled.
                self.log("skip_disabled", tool_name=name,
                         matched=bool(matched))
                continue
            if not matched:
                self.log("no_fire", tool_name=name)
                stored.update(baselines)
                self.save_state(state)  # persist per tool, not pass-end
                continue
            if self.dry_run:
                self.log("dry_run_would_fire", tool_name=name,
                         reasons=matched)
                verdicts.append(
                    f"DRY-RUN WOULD-FIRE: {name} ({'; '.join(matched)})")
                continue  # dry-run never advances baselines
            exit_code, first, _out, timed_out = self.run_tool(name, cfg)
            if timed_out:
                # Failed evaluation: log it, do NOT advance this tool's
                # baselines (the change stays unconsumed and retries on
                # a later pass), persist what the pass has so far, and
                # continue with the next tool instead of dying here.
                self.log("tool_timeout", tool_name=name, reasons=matched,
                         timeout_seconds=self.tool_timeout(cfg),
                         tool_verdict=first, partial_out=_out[:500])
                now_ts = datetime.datetime.now().timestamp()
                timeouts = state.setdefault("timeouts", {})
                prev = timeouts.get(name, {})
                consec = prev.get("consecutive_timeouts", 0) + 1
                backoff_s = self.backoff_window(cfg)
                backoff_ts = now_ts + backoff_s
                timeouts[name] = {
                    "last_timeout": now_iso(now_ts),
                    "last_timeout_epoch": now_ts,
                    "backoff_until": now_iso(backoff_ts),
                    "backoff_until_epoch": backoff_ts,
                    "consecutive_timeouts": consec,
                    "timeout_seconds": self.tool_timeout(cfg)
                }
                self.save_state(state)
                continue
            state.setdefault("timeouts", {}).pop(name, None)
            changed = first.startswith("CHANGE")
            manifest = None
            if exit_code == 0 and changed:
                manifest = self.write_manifest(name, cfg, matched, first)
            self.log("fire", tool_name=name, reasons=matched,
                     tool_exit=exit_code, tool_verdict=first,
                     changed=changed, manifest=manifest)
            stored.update(baselines)
            self.save_state(state)  # persist per tool, not pass-end
            verdicts.append(
                f"CHANGE: trigger fired {name} "
                f"[{'; '.join(matched)}] -> {first or '(no output)'}")
        self.save_state(state)
        self.heartbeat("dry-run" if self.dry_run else "run")
        for line in verdicts:
            print(line)
        return 0


def watchdog(state_dir, max_age_min):
    hb = Path(state_dir) / "heartbeat.json"
    log_path = Path(state_dir) / "trigger-watcher.log.jsonl"
    age_min, detail = None, ""
    try:
        doc = json.loads(hb.read_text())
        age_min = (datetime.datetime.now().timestamp()
                   - float(doc["epoch"])) / 60.0
        detail = f"last heartbeat {doc.get('ts')} mode={doc.get('mode')}"
    except Exception as exc:
        detail = f"heartbeat unreadable: {exc}"
    healthy = age_min is not None and age_min <= max_age_min
    rec = {"ts": now_iso(), "tool": "trigger-watcher",
           "event": "watchdog_ok" if healthy else "watchdog_alarm",
           "heartbeat_age_min": round(age_min, 2) if age_min is not None
           else None, "max_age_min": max_age_min, "detail": detail}
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    if healthy:
        return 0  # silent when healthy
    print(f"ALARM: trigger-watcher heartbeat stale/absent "
          f"(age_min={rec['heartbeat_age_min']}, max={max_age_min}) — "
          f"{detail}")
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Unified trigger watcher")
    sub = ap.add_subparsers(dest="mode", required=True)
    pr = sub.add_parser("run")
    pr.add_argument("--dry-run", action="store_true")
    pr.add_argument("--table", default=str(DEFAULT_TABLE))
    pr.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    pw = sub.add_parser("watchdog")
    pw.add_argument("--max-age-min", type=float, default=15)
    pw.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    a = ap.parse_args(argv)
    if a.mode == "run":
        return Watcher(a.table, a.state_dir, dry_run=a.dry_run).run()
    return watchdog(a.state_dir, a.max_age_min)


if __name__ == "__main__":
    sys.exit(main())
