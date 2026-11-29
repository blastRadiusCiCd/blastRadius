#!/usr/bin/env python3
"""Battery for seat_poker.py. Runs only in temp copies with stub dispatchers
via SEAT_POKER_*_CMD env vars; never touches the real queues."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent
SEATS = ["grok", "groq", "cami"]
results = []

def report(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" -- {detail}" if detail and not ok else ""))

STUBS = {
    "ok": '#!/bin/sh\necho "VERDICT OK"\n',
    "429": '#!/bin/sh\necho "429 rate_limit exceeded"\n',
    "cost": '#!/bin/sh\necho "done cost_usd: 4.00"\n',
    "fail": '#!/bin/sh\necho "some error"\nexit 3\n',
    "disconnect": '#!/bin/sh\necho "Traceback: requests.exceptions.ConnectionError: HTTPSConnectionPool: Remote end closed connection without response (RemoteDisconnected)"\nexit 1\n',
    "mixed": '#!/bin/sh\ncase "$1" in *fail*) echo "Traceback: requests.exceptions.ConnectionError: HTTPSConnectionPool: Remote end closed connection without response (RemoteDisconnected)"; exit 1;; *) echo "VERDICT OK";; esac\n',
    "mixed429": '#!/bin/sh\ncase "$1" in *rl*) echo "429 rate_limit exceeded";; *) echo "VERDICT OK";; esac\n',
    "flaky": '#!/bin/sh\nc=$(cat flaky.count 2>/dev/null || echo 0); c=$((c+1)); echo $c > flaky.count; if [ "$c" -lt 2 ]; then echo "Traceback: requests.exceptions.ConnectionError: HTTPSConnectionPool: Remote end closed connection without response (RemoteDisconnected)"; exit 1; fi; echo "VERDICT OK"\n',
}

class Env:
    def __init__(self, cfg_mut=None):
        self.dir = Path(tempfile.mkdtemp(prefix="seat-poker-battery-"))
        shutil.copy(TOOL / "seat_poker.py", self.dir / "seat_poker.py")
        cfg = json.loads((TOOL / "config.json").read_text())
        if cfg_mut:
            cfg_mut(cfg)
        (self.dir / "config.json").write_text(json.dumps(cfg))
        for s in SEATS:
            (self.dir / "queues" / s / "pending").mkdir(parents=True)
            (self.dir / "queues" / s / "done").mkdir(parents=True)
        self.stubs = {}
        for name, body in STUBS.items():
            p = self.dir / f"stub_{name}.sh"
            p.write_text(body); p.chmod(0o755); self.stubs[name] = p
    def seed(self, seat, names):
        for n in names:
            (self.dir / "queues" / seat / "pending" / n).write_text(f"packet {n}\n")
    def run(self, stubmap=None):
        stubmap = stubmap or {}
        env = dict(os.environ)
        for s in SEATS:
            stub = self.stubs[stubmap.get(s, "ok")]
            env[f"SEAT_POKER_{s.upper()}_CMD"] = f"{stub} {{packet}}"
        return subprocess.run([sys.executable, "seat_poker.py"], cwd=self.dir,
                              env=env, capture_output=True, text=True, timeout=120)
    def log(self):
        p = self.dir / "seat-poker-log.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
    def state(self):
        return json.loads((self.dir / "seat-poker-state.json").read_text())
    def pending(self, seat):
        return sorted(p.name for p in (self.dir / "queues" / seat / "pending").glob("*.txt"))
    def done(self, seat):
        return sorted(p.name for p in (self.dir / "queues" / seat / "done").iterdir())
    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)

# 1. empty queues -> no-op, rc 0, no started records
e = Env()
try:
    r = e.run()
    report("empty", r.returncode == 0 and not [x for x in e.log() if x.get("event") == "started"], f"rc={r.returncode} out={r.stdout} {r.stderr}")
finally: e.cleanup()

# 2. oldest first: groq [b.txt, a.txt] -> only a.txt dispatched, with verdict
e = Env()
try:
    e.seed("groq", ["b.txt", "a.txt"]); r = e.run()
    report("oldest_first", r.returncode == 0 and "a.txt" in e.done("groq")
           and "a.verdict.txt" in e.done("groq") and e.pending("groq") == ["b.txt"],
           f"done={e.done('groq')} pending={e.pending('groq')}")
finally: e.cleanup()

# 3. inflight marker blocks only that seat
e = Env()
try:
    (e.dir / "queues" / "groq" / ".inflight").write_text("other-attempt")
    e.seed("groq", ["g1.txt"]); e.seed("grok", ["k1.txt"]); r = e.run()
    report("inflight_blocks_one_seat", r.returncode == 0 and e.pending("groq") == ["g1.txt"]
           and "k1.txt" in e.done("grok"), f"groq_pending={e.pending('groq')} grok_done={e.done('grok')}")
finally: e.cleanup()

# 4. rate limit pauses only that seat
e = Env()
try:
    e.seed("grok", ["k1.txt"]); e.seed("groq", ["g1.txt"])
    r = e.run({"grok": "429", "groq": "ok"})
    st = e.state(); log = e.log()
    report("rate_limit_pauses_only_that_seat",
           r.returncode == 0 and st["seats"]["grok"]["pause_until"] > time.time()
           and any(x.get("event") == "closing" and x.get("seat") == "grok" and x.get("error_class") == "rate_limited" for x in log)
           and any(x.get("event") == "paused" and x.get("seat") == "grok" for x in log)
           and "g1.txt" in e.done("groq"),
           f"pause_until={st['seats']['grok'].get('pause_until')} now={time.time()} log={log}")
finally: e.cleanup()

# 5. hourly cap: groq hourly_cap=1 -> second run skips
e = Env(cfg_mut=lambda c: c["groq"].__setitem__("hourly_cap", 1))
try:
    e.seed("groq", ["g1.txt"]); e.run()
    e.seed("groq", ["g2.txt"]); e.run()
    report("hourly_cap", "g1.txt" in e.done("groq") and e.pending("groq") == ["g2.txt"],
           f"done={e.done('groq')} pending={e.pending('groq')}")
finally: e.cleanup()

# 6. spend guard: cost stub reports 4.00, cap 10.00 -> exactly 3 of 4 dispatch
e = Env(cfg_mut=lambda c: c.__setitem__("grok_daily_spend_cap_usd", 10.00))
try:
    e.seed("grok", ["k1.txt", "k2.txt", "k3.txt", "k4.txt"])
    for _ in range(4):
        e.run({"grok": "cost"})
    dispatched = [n for n in e.done("grok") if n.endswith(".txt") and not n.endswith(".verdict.txt")]
    report("spend_guard", len(dispatched) == 3 and len(e.pending("grok")) == 1
           and abs(e.state()["grok_spend_day_usd"] - 12.00) < 1e-9,
           f"dispatched={dispatched} pending={e.pending('grok')} spend={e.state().get('grok_spend_day_usd')}")
finally: e.cleanup()

# 7. log pairs: every started has exactly one closing with same attempt_id
e = Env()
try:
    e.seed("groq", ["g1.txt"]); e.seed("grok", ["k1.txt"]); e.run()
    log = e.log()
    started = [x for x in log if x.get("event") == "started"]
    closing = [x for x in log if x.get("event") == "closing"]
    ok = len(started) == 2 and len(closing) == 2 and all(
        sum(1 for c in closing if c.get("attempt_id") == s.get("attempt_id")) == 1 for s in started)
    report("log_pairs", ok, f"started={len(started)} closing={len(closing)}")
finally: e.cleanup()

# 8. marker cleanup on failure: stub exits 3 -> .inflight gone, closing ok=false
e = Env()
try:
    e.seed("groq", ["g1.txt"]); r = e.run({"groq": "fail"})
    log = e.log()
    report("marker_cleanup_on_failure",
           r.returncode == 0 and not (e.dir / "queues" / "groq" / ".inflight").exists()
           and any(x.get("event") == "closing" and x.get("seat") == "groq" and x.get("ok") is False for x in log),
           f"inflight_exists={(e.dir / 'queues' / 'groq' / '.inflight').exists()} log={log}")
finally: e.cleanup()

# 9. provider disconnect on a non-grok seat (groq): re-queued with
#    ATTEMPT bumped each RUN (one attempt per run is unchanged there),
#    parked as <stem>.failed.txt with the last error preserved on the
#    3rd failure. The grok in-run equivalent is cases 15/16.
e = Env()
try:
    e.seed("groq", ["g1.txt"])
    r1 = e.run({"groq": "disconnect"})
    txt1 = (e.dir / "queues" / "groq" / "pending" / "g1.txt").read_text() if e.pending("groq") == ["g1.txt"] else ""
    r2 = e.run({"groq": "disconnect"})
    txt2 = (e.dir / "queues" / "groq" / "pending" / "g1.txt").read_text() if e.pending("groq") == ["g1.txt"] else ""
    r3 = e.run({"groq": "disconnect"})
    failed = e.dir / "queues" / "groq" / "done" / "g1.failed.txt"
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "groq"]
    report("provider_fail_requeues_then_parks",
           r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
           and "ATTEMPT: 2" in txt1 and "ATTEMPT: 3" in txt2
           and e.pending("groq") == [] and "g1.failed.txt" in e.done("groq")
           and failed.exists() and "Remote end closed" in failed.read_text()
           and [c.get("attempts") for c in closings] == [1, 2, 3]
           and all(c.get("ok") is False for c in closings),
           f"txt1={txt1!r} txt2={txt2!r} pending={e.pending('groq')} done={e.done('groq')} closings={closings}")
finally: e.cleanup()

# 10. 429 is NOT re-queued: seat pause path instead, packet consumed as before
e = Env()
try:
    e.seed("grok", ["k1.txt"]); r = e.run({"grok": "429"})
    report("rate_limit_not_requeued",
           r.returncode == 0 and e.pending("grok") == [] and "k1.txt" in e.done("grok")
           and e.state()["seats"]["grok"]["pause_until"] > time.time(),
           f"pending={e.pending('grok')} done={e.done('grok')}")
finally: e.cleanup()

# 11. success path unchanged: packet + verdict in done, closing ok, attempts=1
e = Env()
try:
    e.seed("groq", ["g1.txt"]); r = e.run()
    log = e.log()
    report("success_done_as_before",
           r.returncode == 0 and "g1.txt" in e.done("groq") and "g1.verdict.txt" in e.done("groq")
           and e.pending("groq") == []
           and any(x.get("event") == "closing" and x.get("ok") is True and x.get("attempts") == 1 for x in log),
           f"done={e.done('groq')} log={log}")
finally: e.cleanup()

# 12. grok batch: 4 pending -> 3 packets settled in ONE run (batch 3);
#     the transport-failing packet burns its whole budget in-run
#     (3 attempts, immediate retries) and parks; the 4th packet is
#     untouched. Closings: a=1, b-fail=3, c=1 -> 5; hour_count 5.
e = Env()
try:
    e.seed("grok", ["a.txt", "b-fail.txt", "c.txt", "d.txt"])
    r = e.run({"grok": "mixed"})
    done = e.done("grok"); pend = e.pending("grok")
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "grok"]
    summary = [x for x in e.log() if x.get("event") == "run_summary" and x.get("seat") == "grok"]
    report("batch_dispatch_and_immediate_retry_parks",
           r.returncode == 0
           and "a.txt" in done and "a.verdict.txt" in done
           and "c.txt" in done and "c.verdict.txt" in done
           and "b-fail.failed.txt" in done
           and pend == ["d.txt"]
           and len(closings) == 5 and e.state()["seats"]["grok"]["hour_count"] == 5
           and len(summary) == 1 and summary[0].get("attempts_made") == 5
           and summary[0].get("first_try_successes") == 2
           and summary[0].get("retry_successes") == 0
           and summary[0].get("exhausted") == 1,
           f"done={done} pending={pend} closings={len(closings)} summary={summary} out={r.stdout}")
finally: e.cleanup()

# 13. grok batch respects the hourly cap mid-batch: cap 2 -> 2 of 3 go
e = Env(cfg_mut=lambda c: c["grok"].__setitem__("hourly_cap", 2))
try:
    e.seed("grok", ["k1.txt", "k2.txt", "k3.txt"]); r = e.run()
    report("batch_respects_hourly_cap",
           r.returncode == 0 and len([n for n in e.done("grok") if n.endswith(".txt") and not n.endswith(".verdict.txt")]) == 2
           and e.pending("grok") == ["k3.txt"] and e.state()["seats"]["grok"]["hour_count"] == 2,
           f"done={e.done('grok')} pending={e.pending('grok')}")
finally: e.cleanup()

# 14. 429 mid-batch stops the rest of the batch: first packet lands,
#     the 429 packet is consumed as before, the third never dispatches
e = Env()
try:
    e.seed("grok", ["a.txt", "b-rl.txt", "c.txt"])
    r = e.run({"grok": "mixed429"})
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "grok"]
    report("batch_rate_limit_stops_rest",
           r.returncode == 0 and "a.txt" in e.done("grok") and "b-rl.txt" in e.done("grok")
           and e.pending("grok") == ["c.txt"] and len(closings) == 2
           and e.state()["seats"]["grok"]["pause_until"] > time.time(),
           f"done={e.done('grok')} pending={e.pending('grok')} closings={len(closings)}")
finally: e.cleanup()

# 15. grok immediate retry: transport failure then success on the
#     retry, SAME run -> settled as a normal success; both attempts
#     logged as their own started/closing pairs; run_summary counts it
#     as a retry success, not a first-try success
e = Env()
try:
    e.seed("grok", ["k1.txt"]); r = e.run({"grok": "flaky"})
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "grok"]
    started = [x for x in e.log() if x.get("event") == "started" and x.get("seat") == "grok"]
    summary = [x for x in e.log() if x.get("event") == "run_summary" and x.get("seat") == "grok"]
    report("immediate_retry_then_success",
           r.returncode == 0 and "k1.txt" in e.done("grok") and "k1.verdict.txt" in e.done("grok")
           and e.pending("grok") == []
           and len(started) == 2
           and [c.get("attempts") for c in closings] == [1, 2]
           and closings[0].get("ok") is False and closings[1].get("ok") is True
           and len(summary) == 1 and summary[0].get("attempts_made") == 2
           and summary[0].get("first_try_successes") == 0
           and summary[0].get("retry_successes") == 1
           and summary[0].get("exhausted") == 0,
           f"done={e.done('grok')} pending={e.pending('grok')} closings={closings} summary={summary} out={r.stdout}")
finally: e.cleanup()

# 16. grok immediate retry exhaustion: transport failure x3 in ONE run
#     -> parked same run as <stem>.failed.txt, error preserved, three
#     closings with attempts [1, 2, 3], run_summary exhausted=1
e = Env()
try:
    e.seed("grok", ["k1.txt"]); r = e.run({"grok": "disconnect"})
    failed = e.dir / "queues" / "grok" / "done" / "k1.failed.txt"
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "grok"]
    summary = [x for x in e.log() if x.get("event") == "run_summary" and x.get("seat") == "grok"]
    report("immediate_retry_exhausts_and_parks",
           r.returncode == 0 and e.pending("grok") == [] and "k1.failed.txt" in e.done("grok")
           and failed.exists() and "Remote end closed" in failed.read_text()
           and [c.get("attempts") for c in closings] == [1, 2, 3]
           and all(c.get("ok") is False for c in closings)
           and len(summary) == 1 and summary[0].get("attempts_made") == 3
           and summary[0].get("first_try_successes") == 0
           and summary[0].get("retry_successes") == 0
           and summary[0].get("exhausted") == 1,
           f"pending={e.pending('grok')} done={e.done('grok')} closings={closings} summary={summary} out={r.stdout}")
finally: e.cleanup()

# 17. grok 429: NO immediate retry -- exactly one attempt, seat paused
e = Env()
try:
    e.seed("grok", ["k1.txt"]); r = e.run({"grok": "429"})
    started = [x for x in e.log() if x.get("event") == "started" and x.get("seat") == "grok"]
    closings = [x for x in e.log() if x.get("event") == "closing" and x.get("seat") == "grok"]
    report("rate_limit_no_immediate_retry",
           r.returncode == 0 and len(started) == 1 and len(closings) == 1
           and closings[0].get("error_class") == "rate_limited"
           and e.state()["seats"]["grok"]["pause_until"] > time.time(),
           f"started={len(started)} closings={closings}")
finally: e.cleanup()

n = sum(results)
print(f"BATTERY: {n}/{len(results)} PASS")
sys.exit(0 if n == len(results) else 1)
