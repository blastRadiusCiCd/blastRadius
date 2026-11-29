import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from datetime import timezone, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path.home()
SEATS = ["grok", "groq", "cami"]
CONFIG_PATH = BASE / "config.json"
STATE_PATH = BASE / "seat-poker-state.json"
LOG_PATH = BASE / "seat-poker-log.jsonl"
XAI = HOME / "workspace/custom-connectors/custom.xai/bin/xai.py"
GROQCLI = HOME / "workspace/custom-connectors/custom.groq/bin/groq.py"
GROQ_CHARTER = HOME / "workspace/courier/charters/groq.md"
DWC = HOME / "workspace/agent-system-notes/drive-worker-client.py"
COURIER = HOME / "workspace/courier/run-courier.sh"
CAMI_INBOX = "174o_BYg5toOemA9Ly-1hgnwHDzXRcR-6"
CAMI_OUTBOX = "1EG29u2TlM1bufVDpCA_Vq6UGXCthGRrD"

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def load_config():
    return json.loads(CONFIG_PATH.read_text())

def load_state(cfg):
    if STATE_PATH.exists():
        state = json.loads(STATE_PATH.read_text())
    else:
        state = {"seats": {s: {"hour_bucket": -1, "hour_count": 0, "day": "", "day_count": 0, "pause_until": 0} for s in SEATS}, "grok_day": "", "grok_spend_day_usd": 0.0}
    hb = int(time.time() // 3600)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    seats = state.setdefault("seats", {})
    for s in SEATS:
        seat = seats.setdefault(s, {"hour_bucket": -1, "hour_count": 0, "day": "", "day_count": 0, "pause_until": 0})
        if seat.get("hour_bucket") != hb:
            seat["hour_count"] = 0
            seat["hour_bucket"] = hb
        if seat.get("day") != today:
            seat["day_count"] = 0
            seat["day"] = today
    if state.get("grok_day") != today:
        state["grok_spend_day_usd"] = 0.0
        state["grok_day"] = today
    return state

def save_state(state):
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    os.replace(tmp, STATE_PATH)

def log_rec(rec):
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")

MAX_ATTEMPTS = 3
ATTEMPT_RE = re.compile(r"^ATTEMPT:\s*(\d+)\s*$", re.M)
# Provider/transport failure signatures in a failed dispatch's output:
# disconnects, timeouts, 5xx. A 429 is handled by the seat-pause path
# before this is consulted, and a failure whose output carries none of
# these markers is a content/verdict failure and is NOT retried.
TRANSPORT_MARKERS = [
    "remotedisconnected", "remote end closed connection",
    "connectionerror", "connection reset", "connection refused",
    "connection aborted", "broken pipe", "eof occurred",
    "readtimeout", "connecttimeout", "timed out", "timeout:",
    "internal server error", "bad gateway", "service unavailable",
    "temporarily unavailable", "gateway timeout",
    "server_error", "service_unavailable", "overloaded",
    "500 internal", "502 bad", "503 service", "504 gateway",
    "http 500", "http 502", "http 503", "http 504", "http 529",
    "status 500", "status 502", "status 503", "status 504", "status 529",
]

def packet_attempt(text):
    m = ATTEMPT_RE.search(text or "")
    return int(m.group(1)) if m else 1

def bump_attempt(text, n):
    if ATTEMPT_RE.search(text or ""):
        return ATTEMPT_RE.sub(f"ATTEMPT: {n}", text, count=1)
    return f"ATTEMPT: {n}\n" + (text or "")

def is_transport_failure(err, verdict):
    if err == "exit_-1":
        return True
    low = (verdict or "").lower()
    return any(m in low for m in TRANSPORT_MARKERS)

def parse_cost(text):
    text = text or ""
    m = re.search(r"cost_usd[:= ]+\$?([0-9]+(?:\.[0-9]+)?)", text) or re.search(r"\$([0-9]+\.[0-9]{2})", text)
    return float(m.group(1)) if m else None

def run_cmd(argv_or_shell, timeout, shell=False):
    try:
        p = subprocess.run(argv_or_shell, capture_output=True, text=True, timeout=timeout, shell=shell)
        return (p.returncode, (p.stdout or "") + (p.stderr or ""))
    except subprocess.TimeoutExpired as exc:
        out = ""
        for part in (exc.stdout, exc.stderr):
            if part:
                out += part if isinstance(part, str) else part.decode("utf-8", "replace")
        return (-1, "TIMEOUT: " + out)

def dispatch_env(seat, packet, template):
    cmd = template.replace("{packet}", shlex.quote(str(packet)))
    rc, out = run_cmd(cmd, timeout=1200, shell=True)
    return (rc == 0, out, None if rc == 0 else f"exit_{rc}", parse_cost(out))

def dispatch_grok(packet, timeout):
    argv = ["python3", str(XAI), "respond", "--model", "grok-4.7", "--input-file", str(packet), "--max-out", "6000"]
    rc, out = run_cmd(argv, timeout)
    verdict, cost = out, parse_cost(out)
    try:
        d = json.loads(out)
        if isinstance(d, dict):
            if "text" in d:
                verdict = d["text"]
            ticks = (d.get("usage") or {}).get("cost_in_usd_ticks")
            if ticks:
                cost = ticks / 1e10
    except (json.JSONDecodeError, TypeError, ValueError):
        pass
    return (rc == 0, verdict, None if rc == 0 else f"exit_{rc}", cost)

def dispatch_groq(packet, timeout):
    argv = ["python3", str(GROQCLI), "chat", "--model", "openai/gpt-oss-120b", "--system-file", str(GROQ_CHARTER), "--input-file", str(packet), "--max-out", "3000"]
    rc, out = run_cmd(argv, timeout)
    verdict = out
    try:
        d = json.loads(out)
        if isinstance(d, dict) and "text" in d:
            verdict = d["text"]
    except (json.JSONDecodeError, TypeError, ValueError):
        pass
    return (rc == 0, verdict, None if rc == 0 else f"exit_{rc}", parse_cost(out))

def dispatch_cami(packet, timeout):
    name = f"FOR-CAMI__{packet.stem}__2026-11-28.txt"
    rc, out = run_cmd(["python3", str(DWC), "create", "--folder", CAMI_INBOX, "--name", name, "--file", str(packet)], 300)
    if rc != 0:
        return (False, out, "cami_step_failed", None)
    rc, out = run_cmd([str(COURIER)], 900)
    if rc != 0:
        return (False, out, "cami_step_failed", None)
    target = "RESULT__" + name
    fid = None
    for _attempt in range(3):
        rc, out = run_cmd(["python3", str(DWC), "list", "--folder", CAMI_OUTBOX], 300)
        if rc == 0:
            try:
                files = json.loads(out).get("files", [])
            except Exception:
                files = []
            hit = next((f for f in files if f.get("Name") == target), None)
            if hit:
                fid = hit.get("ID")
                break
        time.sleep(20)
    if fid is None:
        return (False, "RESULT not found in outbox JSON listing for " + target, "cami_step_failed", None)
    tmp = BASE / f".cami-result-{packet.stem}.txt"
    rc, gout = run_cmd(["python3", str(DWC), "get", "--file-id", fid, "--out", str(tmp)], 300)
    if rc != 0:
        return (False, gout, "cami_step_failed", None)
    try:
        verdict = tmp.read_text()
    finally:
        if tmp.exists():
            tmp.unlink()
    return (True, verdict, None, None)


def guard_block(seat, cfg, state):
    """Skip reason if the seat may not dispatch right now, else None.
    Checked before every dispatch, so caps and pauses that change
    mid-batch (accumulated spend, a 429 pause) stop the rest of a batch."""
    st, scfg, now = state["seats"][seat], cfg[seat], time.time()
    if st["pause_until"] > now:
        return "paused"
    if st["hour_count"] >= scfg["hourly_cap"]:
        return "hourly_cap"
    if scfg.get("daily_cap") is not None and st["day_count"] >= scfg["daily_cap"]:
        return "daily_cap"
    if seat == "grok" and state["grok_spend_day_usd"] >= cfg["grok_daily_spend_cap_usd"]:
        return "spend_guard"
    return None

def attempt_once(seat, cfg, state, packet, done):
    """One dispatch attempt on packet, settled exactly as a single
    attempt has always settled: its own started/closing log pair,
    counters and spend updated, and the packet consumed (verdict file),
    re-queued in pending/ with its ATTEMPT header bumped (transport
    failure with attempts left; the failed output is not kept as a
    verdict), or parked in done/ as <stem>.failed.txt with the last
    error preserved (final transport failure). Returns (outcome, err,
    attempts_so_far, ok) with outcome in {"done", "requeue", "parked"}."""
    st, scfg, now = state["seats"][seat], cfg[seat], time.time()
    attempt = uuid.uuid4().hex[:12]
    log_rec({"ts": now_iso(), "seat": seat, "packet": packet.name, "event": "started", "attempt_id": attempt})
    try:
        ptext = packet.read_text(encoding="utf-8", errors="replace")
    except OSError:
        ptext = ""
    attempts_so_far = packet_attempt(ptext)
    template = os.environ.get(f"SEAT_POKER_{seat.upper()}_CMD")
    timeout = scfg["dispatch_timeout_s"]
    if template:
        ok, verdict, err, cost = dispatch_env(seat, packet, template)
    elif seat == "grok":
        ok, verdict, err, cost = dispatch_grok(packet, timeout)
    elif seat == "groq":
        ok, verdict, err, cost = dispatch_groq(packet, timeout)
    else:
        ok, verdict, err, cost = dispatch_cami(packet, timeout)
    low = verdict.lower()
    if "429" in verdict or "rate_limit" in low or "rate limit" in low:
        ok, err = False, "rate_limited"
        st["pause_until"] = int(now) + 3600
        log_rec({"ts": now_iso(), "seat": seat, "event": "paused", "pause_until": st["pause_until"], "error_class": "rate_limited"})
    transport = (not ok) and err != "rate_limited" and is_transport_failure(err, verdict)
    if transport and attempts_so_far < MAX_ATTEMPTS:
        packet.write_text(bump_attempt(ptext, attempts_so_far + 1), encoding="utf-8")
        vfile = None
        outcome = "requeue"
    elif transport:
        vfile = done / (packet.stem + ".failed.txt")
        vfile.write_text(
            f"PARKED: provider/transport failure on attempt {attempts_so_far} of {MAX_ATTEMPTS}\n"
            f"LAST ERROR:\n{verdict}\n--- ORIGINAL PACKET ---\n{ptext}",
            encoding="utf-8")
        packet.unlink()
        outcome = "parked"
    else:
        vfile = done / (packet.stem + ".verdict.txt")
        vfile.write_text(verdict, encoding="utf-8")
        shutil.move(str(packet), str(done / packet.name))
        outcome = "done"
    st["hour_count"] += 1
    st["day_count"] += 1
    if seat == "grok":
        state["grok_spend_day_usd"] = round(state["grok_spend_day_usd"] + (cost if cost is not None else cfg["grok_cost_per_call_usd"]), 4)
    log_rec({"ts": now_iso(), "seat": seat, "packet": packet.name, "event": "closing", "attempt_id": attempt, "attempts": attempts_so_far, "ok": ok, "error_class": err, "verdict_file": (str(vfile) if vfile is not None else None)})
    save_state(state)
    return (outcome, err, attempts_so_far, ok)

def dispatch_oldest(seat, cfg, state, pend, done, marker, exclude, stats=None):
    """Dispatch the oldest pending packet whose name is not in exclude
    (names already attempted this run). For grok, a transport failure
    is retried IMMEDIATELY in this same run until the packet's attempt
    budget (MAX_ATTEMPTS total) is spent -- Robb, 2026-11-29: "retry
    dead groks immediately, not every 10 minutes" -- superseding the
    earlier per-run attempted-set spacing for this seat; the guards are
    re-checked before each retry, so a cap or the spend guard still
    stops the retries and leaves the packet re-queued. A 429 pauses
    the seat with NO retry, and a content/verdict failure consumes as
    before. Other seats keep one attempt per run. When stats is given
    (grok), it accumulates attempts_made / first_try_successes /
    retry_successes / exhausted for the run summary. Returns
    "rate_limited" or "blocked" when the caller should stop the batch,
    "empty" when nothing is left to try, else "ok"."""
    packets = [p for p in sorted(pend.glob("*.txt")) if p.name not in exclude]
    if not packets:
        return "empty"
    packet = packets[0]
    exclude.add(packet.name)
    tag = uuid.uuid4().hex[:12]
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, tag.encode())
        os.close(fd)
    except FileExistsError:
        print(f"{seat}: skipped (inflight)")
        return "blocked"
    try:
        while True:
            outcome, err, attempts_so_far, ok = attempt_once(seat, cfg, state, packet, done)
            if stats is not None:
                stats["attempts_made"] += 1
                if ok and attempts_so_far == 1:
                    stats["first_try_successes"] += 1
                elif ok:
                    stats["retry_successes"] += 1
                if outcome == "parked":
                    stats["exhausted"] += 1
            if outcome == "requeue" and seat == "grok" and not guard_block(seat, cfg, state):
                print(f"{seat}: failed {packet.name} {err} (transport failure; retrying immediately)")
                continue
            if outcome == "requeue":
                print(f"{seat}: failed {packet.name} {err} (requeued, attempt {attempts_so_far + 1} next)")
            elif outcome == "parked":
                print(f"{seat}: failed {packet.name} {err} (parked after {attempts_so_far} attempts)")
            else:
                print(f"{seat}: dispatched {packet.name}" if ok else f"{seat}: failed {packet.name} {err}")
            return "rate_limited" if err == "rate_limited" else "ok"
    finally:
        try:
            if marker.read_text().strip() == tag:
                marker.unlink()
        except FileNotFoundError:
            pass

def process_seat(seat, cfg, state):
    qdir = BASE / "queues" / seat
    pend, done, marker = qdir / "pending", qdir / "done", qdir / ".inflight"
    if marker.exists():
        print(f"{seat}: skipped (inflight)")
        return
    if not sorted(pend.glob("*.txt")):
        print(f"{seat}: skipped (empty)")
        return
    block = guard_block(seat, cfg, state)
    if block:
        print(f"{seat}: skipped ({block})")
        return
    # The paid pool seat works several packets per run instead of
    # trickling one per run: config.json sets batch_size for it only.
    # The other seats stay at 1 -- their caps and the courier's serial
    # nature bind there. Dispatches within a batch run sequentially
    # in-run, not in parallel threads: settlement (spend accounting,
    # seat pause, re-queue/park, file moves) is serial in this design,
    # and sequential dispatch keeps every guardrail's semantics exact --
    # caps are re-checked against real accumulated state before each
    # dispatch, and a 429 stops the rest of the batch before any
    # further call is made.
    batch = max(1, int(cfg[seat].get("batch_size", 1)))
    exclude = set()
    # The grok seat carries per-run rate accounting: every attempt is already in
    # the log as its own started/closing pair, and the run closes with
    # one run_summary record so the first-try vs immediate-retry success
    # rate is computable without re-reading stdout.
    stats = {"attempts_made": 0, "first_try_successes": 0, "retry_successes": 0, "exhausted": 0} if seat == "grok" else None
    for _ in range(batch):
        if guard_block(seat, cfg, state):
            break
        if dispatch_oldest(seat, cfg, state, pend, done, marker, exclude, stats) != "ok":
            break
    if stats is not None and stats["attempts_made"]:
        log_rec({"ts": now_iso(), "seat": seat, "event": "run_summary", **stats})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seat", choices=SEATS)
    args = ap.parse_args()
    try:
        cfg = load_config()
    except Exception as e:
        print(e, file=sys.stderr)
        return 2
    state = load_state(cfg)
    for seat in ([args.seat] if args.seat else SEATS):
        try:
            process_seat(seat, cfg, state)
        except Exception as e:
            print(f"{seat}: error {e}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
