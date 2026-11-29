#!/usr/bin/env python3
"""FLARE dispatch tool — the caller-side half of the fleet-transform
Worker (https://fleet-transform.cesconsulting08.workers.dev).

Dispatch architecture (Robb, 2026-11-28): whenever work goes to a
queue-less external worker, three things move together — the LOG
(the shared record both sides read), the TOOL (this dispatcher),
and the JOB.

Verification: Groq — sound with fixes. Grok (round 1) —
SOUND-WITH-FIXES; his seven fixes are implemented here except #6
(worker-side credential — DECLINED by Robert 2026-11-28: the Worker holds no data, secrets, or bindings, so the gate protects log completeness only; revisit if FLARE ever gains a storage binding, a secret, or a workload that matters) and #7 (FORGE handle
polling, recorded for when FORGE dispatches). Key consequences:

- The panel signal is CALLER-OBSERVED, never worker progress: a
  stateless worker returns nothing until its response, and
  free-tier Cloudflare logs never reach us.
- Status is DERIVED at read time, never written. States:
  PROGRESSING (caller pid alive, inside deadline), STALLED (pid
  alive, deadline missed), ABANDONED (pid dead, no terminal),
  DONE (terminal with ok=true only), ERROR (terminal with an
  error_class), UNKNOWN (ambiguous: the worker may have finished
  after a transport failure).
- started records carry pid, deadline_ts, attempt id, source.
  Terminal records carry ok, error_class, http_status, bytes_out.
  One attempt id per dispatch; the first terminal for an attempt
  sticks. Every record is one flushed write().

Usage:
  flare.py run sanitize|hash|chunks <file> --job <JOB-ID> [--caller <CALLER>]
  flare.py status

Call-log integrity (Phase 3, Q4 fix): every row carries a `caller`
field distinguishing dispatcher-actor calls from direct calls. The
fleet dispatcher passes --caller dispatcher-actor; any call without
the flag is recorded with caller "direct" (the default). There is
NO caller block in this tool: detection and reporting only, per the
standing operator decision declining worker/caller rejection.
Provider error/rejection bodies are recorded as call-log rows (the
error terminal carries response_body), never dropped between the
started and terminal records.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = "https://fleet-transform.cesconsulting08.workers.dev"
LOG = Path(__file__).with_name("call-log.jsonl")
UA = {"User-Agent": "flare-dispatch/1.0"}  # Cloudflare 403s the default urllib UA
CALL_TIMEOUT_S = 60
DEADLINE_S = 200  # covers the one transport retry with margin


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(rec):
    line = json.dumps(rec) + "\n"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line)
        f.flush()


def call(endpoint, payload: bytes):
    """Returns (status, body, transport_error). The endpoints are
    pure transforms (idempotent), so one transport retry is safe."""
    last_err = None
    for _attempt in range(2):
        req = urllib.request.Request(BASE + endpoint, data=payload, headers=UA, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=CALL_TIMEOUT_S) as res:
                return res.status, res.read().decode("utf-8", "replace"), None
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace"), None
        except Exception as e:  # IncompleteRead, timeout, reset — retry once
            last_err = f"{type(e).__name__}: {e}"
    return None, "", last_err


def run(endpoint, path, job, caller="direct"):
    data = Path(path).read_bytes()
    if endpoint == "/chunks":
        data = json.dumps({"text": data.decode("utf-8")}).encode()
    attempt = f"{job}@{int(time.time() * 1000)}"
    started = datetime.now().astimezone()
    log({"job": job, "attempt": attempt, "phase": "started", "ts": now_iso(),
         "endpoint": endpoint, "bytes_in": len(data), "source": "prod",
         "caller": caller,
         "pid": os.getpid(),
         "deadline_ts": datetime.fromtimestamp(
             started.timestamp() + DEADLINE_S, started.tzinfo).isoformat(timespec="seconds")})
    t0 = time.time()
    status = None
    body = ""
    terr = None
    try:
        status, body, terr = call(endpoint, data)
    finally:
        # The terminal record is written even when the call dies —
        # only SIGKILL leaves an attempt open, and status() reads
        # that as ABANDONED via the dead pid.
        ms = int((time.time() - t0) * 1000)
        if terr is not None:
            log({"job": job, "attempt": attempt, "phase": "unknown", "ts": now_iso(),
                 "endpoint": endpoint, "ms": ms, "ok": False,
                 "error_class": "transport", "ambiguous": True,
                 "transport_error": terr, "source": "prod", "caller": caller})
        else:
            ok = status == 200
            rec = {"job": job, "attempt": attempt,
                   "phase": "done" if ok else "error", "ts": now_iso(),
                   "endpoint": endpoint, "ms": ms, "ok": ok,
                   "error_class": None if ok else "http",
                   "http_status": status, "bytes_out": len(body.encode()),
                   "source": "prod", "caller": caller}
            if not ok:
                # Q4 fix: the provider error/rejection body is a
                # call-log row field, captured here - not dropped
                # between started and done.
                rec["response_body"] = body[:2000]
            log(rec)
    if terr is not None:
        print(f"transport failure, outcome unknown: {terr}", file=sys.stderr)
        return 1
    sys.stdout.write(body)
    return 0 if status == 200 else 1


def pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False
    except OSError:
        return False


def status():
    attempts = {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue  # a torn tail line is ignored, never fatal
        a = r.get("attempt") or r.get("job")  # pre-attempt records group by job
        if a:
            attempts.setdefault(a, []).append(r)
    now = datetime.now().astimezone()
    jobs = {}
    for a, recs in attempts.items():
        job = recs[0]["job"]
        started = [r for r in recs if r["phase"] == "started"]
        terminals = [r for r in recs if r["phase"] in ("done", "error", "unknown")]
        if terminals:
            t = terminals[0]  # first terminal sticks
            ok = t.get("ok")
            if ok is None:  # legacy records predate the ok field
                ok = t.get("status") == 200 or t.get("http_status") == 200
            if t["phase"] == "done" and ok:
                state = f"DONE {t['ts']} ({t.get('ms', '?')} ms)"
            elif t["phase"] == "unknown":
                state = f"UNKNOWN (ambiguous — worker may have finished; {t.get('transport_error', 'transport')})"
            else:
                state = f"ERROR ({t.get('error_class', '?')} {t.get('http_status', '')})".rstrip()
        elif started:
            s = started[0]
            deadline = datetime.fromisoformat(s["deadline_ts"])
            if pid_alive(s.get("pid")):
                state = "PROGRESSING" if now < deadline else "STALLED (caller alive, deadline missed)"
            else:
                state = "ABANDONED (caller gone, no terminal)"
        else:
            state = "?"
        jobs.setdefault(job, []).append((a, state))
    done_jobs = 0
    for job in sorted(jobs):
        states = jobs[job]
        if any(s.startswith("DONE") for _a, s in states):
            done_jobs += 1
        label = states[-1][1]
        extra = f" (+{len(states) - 1} earlier attempt(s))" if len(states) > 1 else ""
        print(f"{job}: {label}{extra}")
    print(f"jobs: {len(jobs)} total, {done_jobs} done")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["status"]:
        status()
    elif args[:1] == ["run"] and len(args) >= 4 and "--job" in args:
        endpoint = "/" + args[1].lstrip("/")
        job = args[args.index("--job") + 1]
        caller = "direct"
        if "--caller" in args:
            caller = args[args.index("--caller") + 1]
        sys.exit(run(endpoint, args[2], job, caller=caller))
    else:
        print(__doc__)
        sys.exit(2)
