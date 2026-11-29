#!/usr/bin/env python3
"""Bus dispatcher: turns a file bus into a conveyor.

Watches bus/inbox. A package fires ONLY when every admission
condition holds (the trigger law):
  - it arrived through the pen: its id is listed in
    bus/arrivals.log (the poller arrival record; no other writer);
  - its package text carries the owner approval line;
  - its envelope validates (J1 contract rules);
  - no STOP file exists in the bus root.
Admission failures go to dead/ with the failed condition
named in bus/events.log. Nothing is silent.

Firing = one executor invocation per package:
  executor_cmd + [package_dir]
The executor writes return.txt in the package dir and exits
0 (done) or non-zero (failed). The dispatcher then moves the
package to outbox/ or dead/ and writes ack.json.

Concurrency: --slots N (default 1). Above 1, a package fires
only if its declared payload.paths do not intersect the
paths of any package currently in doing/.

Usage:
  dispatcher.py --bus PATH --executor CMD [--slots N] [--once]
"""
import argparse, json, os, shutil, subprocess, sys, time
from datetime import datetime, timezone

KINDS = {"code", "check", "research", "transport", "smoke"}
ROUTES = {"bus-local", "pen-crossing"}
RISKS = {"R0", "R1", "R2"}
REQUIRED = ["id", "kind", "route", "risk", "created", "payload"]
APPROVAL_LINE = "APPROVED: ROBERT"

def now():
    return datetime.now(timezone.utc).isoformat()

def log_event(bus, pkg, what):
    with open(os.path.join(bus, "events.log"), "a") as f:
        f.write(f"{now()}|{pkg}|{what}\n")

def log_exec(bus, rec):
    with open(os.path.join(bus, "exec-log.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")

def validate(pkg_dir, folder_name):
    """Return (ok, reason). Envelope rules per the J1 contract."""
    path = os.path.join(pkg_dir, "package.json")
    if not os.path.isfile(path):
        return False, "package.json missing"
    try:
        with open(path) as f:
            m = json.load(f)
    except Exception:
        return False, "package.json unparseable"
    for field in REQUIRED:
        if field not in m:
            return False, f"required field '{field}' missing"
    if m["id"] != folder_name:
        return False, "id does not match folder name"
    if m["kind"] not in KINDS:
        return False, f"kind '{m['kind']}' not allowed"
    if m["route"] not in ROUTES:
        return False, f"route '{m['route']}' not allowed"
    if m["risk"] not in RISKS:
        return False, f"risk '{m['risk']}' not allowed"
    return True, ""

def has_approval(pkg_dir):
    """The owner approval line must appear in the package text
    (any .txt file in the folder) or in package.json."""
    for name in os.listdir(pkg_dir):
        if name.endswith(".txt") or name == "package.json":
            try:
                with open(os.path.join(pkg_dir, name), errors="ignore") as f:
                    if APPROVAL_LINE in f.read():
                        return True
            except OSError:
                pass
    return False

def arrivals(bus):
    path = os.path.join(bus, "arrivals.log")
    if not os.path.isfile(path):
        return set()
    with open(path) as f:
        return {ln.strip() for ln in f if ln.strip()}

def declared_paths(pkg_dir):
    try:
        with open(os.path.join(pkg_dir, "package.json")) as f:
            m = json.load(f)
        p = m.get("payload", {}).get("paths", [])
        return set(p) if isinstance(p, list) else set()
    except Exception:
        return set()

def move(pkg_dir, dest_root):
    dest = os.path.join(dest_root, os.path.basename(pkg_dir))
    shutil.move(pkg_dir, dest)
    return dest

def write_ack(pkg_dir, ok, note, executor_rc=None):
    ack = {"id": os.path.basename(pkg_dir), "ack_ts": now(),
           "ok": ok, "note": note, "handler": "dispatcher"}
    if executor_rc is not None:
        ack["executor_rc"] = executor_rc
    with open(os.path.join(pkg_dir, "ack.json"), "w") as f:
        json.dump(ack, f, indent=2)

def run_once(bus, executor, slots, running_paths):
    """One admission sweep. Returns number fired."""
    inbox = os.path.join(bus, "inbox")
    doing = os.path.join(bus, "doing")
    outbox = os.path.join(bus, "outbox")
    dead = os.path.join(bus, "dead")
    for d in (inbox, doing, outbox, dead):
        os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(bus, "STOP")):
        return 0
    arrived = arrivals(bus)
    fired = 0
    active_paths = set(running_paths)
    for name in sorted(os.listdir(inbox)):
        if fired >= slots:
            break
        pkg = os.path.join(inbox, name)
        if not os.path.isdir(pkg):
            continue
        # Admission, in law order. Every failure is loud.
        if name not in arrived:
            write_ack(pkg, False, "admission failed: not a pen arrival")
            move(pkg, dead)
            log_event(bus, name, "set aside - not a pen arrival")
            continue
        if not has_approval(pkg):
            write_ack(pkg, False, "admission failed: no owner approval line")
            move(pkg, dead)
            log_event(bus, name, "set aside - no owner approval line")
            continue
        ok, reason = validate(pkg, name)
        if not ok:
            write_ack(pkg, False, f"admission failed: {reason}")
            move(pkg, dead)
            log_event(bus, name, f"set aside - {reason}")
            continue
        paths = declared_paths(pkg)
        if slots > 1 and paths & active_paths:
            log_event(bus, name, "held - path intersection with doing/")
            continue
        claimed = move(pkg, doing)
        log_event(bus, name, "picked up from the inbox")
        t0 = time.time()
        cmd = ([sys.executable, executor, claimed]
               if executor.endswith(".py") else [executor, claimed])
        rc = subprocess.call(cmd)
        dt = round(time.time() - t0, 2)
        if rc == 0:
            write_ack(claimed, True, "executed", rc)
            move(claimed, outbox)
            log_event(bus, name, "finished - executed")
        else:
            write_ack(claimed, False, f"executor failed rc={rc}", rc)
            move(claimed, dead)
            log_event(bus, name, f"set aside - executor failed rc={rc}")
        log_exec(bus, {"id": name, "fired": now(), "secs": dt, "rc": rc})
        active_paths |= paths
        fired += 1
    return fired

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bus", required=True)
    ap.add_argument("--executor", required=True)
    ap.add_argument("--slots", type=int, default=1)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=5.0)
    a = ap.parse_args()
    if a.once:
        run_once(a.bus, a.executor, a.slots, set())
        return
    while True:
        run_once(a.bus, a.executor, a.slots, set())
        time.sleep(a.interval)

if __name__ == "__main__":
    main()
