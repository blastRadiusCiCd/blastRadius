#!/usr/bin/env python3
"""Warp Sentinel battery: runs the real warp_sentinel.py against fixture
signals (stub door, stub Drive client, temp logs/dirs) and asserts every
verdict, including UNKNOWN paths, the pen held-set exclusion, the ymfm
feed actuation, and the grok projection-pacing condition."""
import json
import os
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SENTINEL = os.path.join(HERE, "..", "warp_sentinel.py")
NOW = datetime.fromisoformat("2026-11-28T22:00:00-06:00")
PEN_IN = "1pgYpmRxCLQ5fbz1hwjEC1sy3cAM_nNAH"
PEN_OUT = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"
COU_IN = "174o_BYg5toOemA9Ly-1hgnwHDzXRcR-6"
COU_OUT = "1EG29u2TlM1bufVDpCA_Vq6UGXCthGRrD"

RESULTS = []


def iso(dt):
    return dt.isoformat()


def probe(**over):
    base = {
        "ok": True,
        "heartbeat_ts": iso(NOW - timedelta(minutes=2)),
        "sample_ts": iso(NOW - timedelta(minutes=2)),
        "inbox": 10, "doing": 1, "completed_60m": 0,
        "decisions": [], "corpus_chunks_total": 900,
        "corpus_chunks_remaining": 500,
    }
    base.update(over)
    return base


def decision(decision_s, depth=4, lock=False, reason=None):
    return {"ts": iso(NOW - timedelta(minutes=10)), "decision": decision_s,
            "reason": reason, "queue_depth": depth, "heavy_lock": lock}


DOOR_STUB = """#!/bin/bash
FIX=$(cat "$WS_STUB_FIXTURE")
if echo "$1" | grep -q "feed-pool"; then
  echo "TOPUP $1" >> "$WS_STUB_RECORD"
  echo "added packages to target"
  exit 0
fi
python3 -c '
import json, os, sys
fix = json.load(open(os.environ["WS_STUB_FIXTURE"]))
if fix.get("door_fail"):
    sys.exit(1)
print(json.dumps(fix["probe"]))
'
"""

DRIVE_STUB = """#!/usr/bin/env python3
import json, os, sys
fix = json.load(open(os.environ["WS_STUB_DRIVE"]))
if fix.get("fail"):
    sys.exit(1)
folder = sys.argv[sys.argv.index("--folder") + 1]
print(json.dumps(fix["folders"].get(folder, [])))
"""


def write(path, text, age=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if age is not None:
        ts = (NOW - age).timestamp()
        os.utime(path, (ts, ts))
    return path


def item(name, mod=None):
    return {"Name": name, "Path": name,
            "ModTime": iso(mod or NOW - timedelta(hours=30))}


class Fixture:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="ws-battery-")
        d = self.dir
        self.record = os.path.join(d, "stub-record.txt")
        self.door = write(os.path.join(d, "door.sh"), DOOR_STUB)
        os.chmod(self.door, os.stat(self.door).st_mode | stat.S_IEXEC)
        self.drive = write(os.path.join(d, "drive.py"), DRIVE_STUB)
        self.fixture_json = os.path.join(d, "fixture.json")
        self.drive_json = os.path.join(d, "drive.json")
        self.call_log = os.path.join(d, "call-log.jsonl")
        self.log = os.path.join(d, "sentinel-log.md")
        self.ledger = os.path.join(d, "work-ledger.jsonl")
        self.harvest = os.path.join(d, "status.json")
        self.audits = os.path.join(d, "audits")
        self.agents = os.path.join(d, "agents.json")
        os.makedirs(self.audits, exist_ok=True)
        # Defaults: quiet fleet so each case only moves its own station.
        self.set_probe(probe(inbox=0, doing=0))
        self.set_drive({})
        write(self.call_log, "")
        write(self.ledger, "")
        write(self.harvest, json.dumps(
            {"door": "UP", "packages_total": 0, "bus_heartbeat_raw": ""}))
        write(self.agents, json.dumps({"rows": []}))
        write(os.path.join(self.audits, "test-registry.md"),
              "# TEST REGISTRY\n\n| ID | Finding | Test | Cadence | Last run | Result |\n"
              "|----|---------|------|---------|----------|--------|\n")

    def set_probe(self, probe_obj, door_fail=False):
        write(self.fixture_json, json.dumps(
            {"probe": probe_obj, "door_fail": door_fail}))

    def set_drive(self, folders, fail=False):
        full = {PEN_IN: [], PEN_OUT: [], COU_IN: [], COU_OUT: []}
        full.update(folders)
        write(self.drive_json, json.dumps({"folders": full, "fail": fail}))

    def env(self):
        return dict(os.environ, **{
            "WS_DOOR": self.door, "WS_DRIVE_CLIENT": self.drive,
            "WS_CALL_LOG": self.call_log, "WS_SENTINEL_LOG": self.log,
            "WS_LEDGER": self.ledger, "WS_HARVEST_STATUS": self.harvest,
            "WS_AUDITS_DIR": self.audits, "WS_AGENTS_DATA": self.agents,
            "WS_STUB_FIXTURE": self.fixture_json,
            "WS_STUB_DRIVE": self.drive_json,
            "WS_STUB_RECORD": self.record,
            "WS_NOW": iso(NOW), "WS_FEED_TARGET": "25",
        })

    def run(self):
        proc = subprocess.run([sys.executable, SENTINEL], env=self.env(),
                              capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, "exit %d: %s" % (
            proc.returncode, proc.stderr[-500:])
        return proc.stdout

    def verdict(self, out, station):
        for line in out.splitlines():
            parts = line.split()
            if parts and parts[0] == station and len(parts) > 1:
                return parts[1]
        raise AssertionError("no line for station %s in:\n%s" % (station, out))


def case(name, fn):
    try:
        fn()
        RESULTS.append((name, "PASS", ""))
    except Exception as err:
        RESULTS.append((name, "FAIL", str(err)[:300]))


def expect(fx, out, station, verdict):
    got = fx.verdict(out, station)
    assert got == verdict, "%s: expected %s, got %s" % (station, verdict, got)


# ---------------- ymfm ----------------

def ymfm_working():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=5, inbox=12))
    expect(fx, fx.run(), "ymfm", "WORKING")


def ymfm_idle_starved_actuates():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=0, inbox=4,
                       decisions=[decision("wait", depth=3)]))
    out = fx.run()
    expect(fx, out, "ymfm", "IDLE-WHILE-WAITING")
    record = open(fx.record).read() if os.path.exists(fx.record) else ""
    assert "TOPUP" in record, "feed top-up was not actuated"
    log = open(fx.log).read() if os.path.exists(fx.log) else ""
    assert "DEFECT: ymfm" in log, "defect not written to sentinel log"


def ymfm_idle_not_starved():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=0, inbox=40,
                       decisions=[decision("wait", depth=9)]))
    out = fx.run()
    expect(fx, out, "ymfm", "IDLE-WHILE-WAITING")
    assert not os.path.exists(fx.record), "actuated despite stocked inbox"


def ymfm_gate_bound_is_working():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=0, inbox=10, decisions=[
        decision("defer_hot", depth=5, reason="hysteresis")
        for _ in range(10)]))
    expect(fx, fx.run(), "ymfm", "WORKING")


def ymfm_no_work():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=0, inbox=0, doing=0))
    expect(fx, fx.run(), "ymfm", "NO-WORK-WAITING")


def ymfm_stale_unknown():
    fx = Fixture()
    fx.set_probe(probe(heartbeat_ts=iso(NOW - timedelta(minutes=30)),
                       sample_ts=iso(NOW - timedelta(minutes=30))))
    expect(fx, fx.run(), "ymfm", "UNKNOWN")


def ymfm_door_down_stale_mirror_unknown():
    fx = Fixture()
    fx.set_probe(probe(), door_fail=True)
    write(fx.harvest, json.dumps({
        "door": "DOWN", "packages_total": 628,
        "bus_heartbeat_raw": '{"ts": "%s"}' % iso(NOW - timedelta(hours=3))}))
    expect(fx, fx.run(), "ymfm", "UNKNOWN")


def ymfm_door_down_fresh_mirror_working():
    fx = Fixture()
    fx.set_probe(probe(), door_fail=True)
    write(fx.harvest, json.dumps({
        "door": "DOWN", "packages_total": 628,
        "bus_heartbeat_raw": '{"ts": "%s"}' % iso(NOW - timedelta(minutes=2))}))
    write(fx.ledger, json.dumps(
        {"id": "FEED2-0001-EMBED", "ack_ts": iso(NOW - timedelta(minutes=9))}) + "\n")
    expect(fx, fx.run(), "ymfm", "WORKING")


# ---------------- FLARE ----------------

def flare_working():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=3, inbox=8))
    write(fx.call_log, json.dumps({
        "job": "J", "phase": "started", "source": "prod",
        "ts": iso(NOW - timedelta(hours=1))}) + "\n")
    expect(fx, fx.run(), "flare", "WORKING")


def flare_idle_while_node_active():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=3, inbox=8))
    write(fx.call_log, json.dumps({
        "endpoint": "/health", "kind": "smoke",
        "ts": iso(NOW - timedelta(hours=1))}) + "\n")
    expect(fx, fx.run(), "flare", "IDLE-WHILE-WAITING")


def flare_quiet_fleet():
    fx = Fixture()
    fx.set_probe(probe(completed_60m=0, inbox=0, doing=0))
    write(fx.call_log, "")
    expect(fx, fx.run(), "flare", "NO-WORK-WAITING")


def flare_missing_log_unknown():
    fx = Fixture()
    fx.call_log = os.path.join(fx.dir, "does-not-exist.jsonl")
    expect(fx, fx.run(), "flare", "UNKNOWN")


# ---------------- pen ----------------

def pen_working_recent_return():
    fx = Fixture()
    fx.set_drive({
        PEN_IN: [item("ARCH-000085-PACKAGE.txt"), item("ARCH-000086-PACKAGE.txt")],
        PEN_OUT: [item("ARCH-000085-RESULT.json", NOW - timedelta(hours=1))],
    })
    expect(fx, fx.run(), "pen", "WORKING")


def pen_idle_no_recent_return():
    fx = Fixture()
    fx.set_drive({
        PEN_IN: [item("ARCH-000085-PACKAGE.txt")],
        PEN_OUT: [item("ARCH-000072-RESULT.json", NOW - timedelta(hours=10))],
    })
    expect(fx, fx.run(), "pen", "IDLE-WHILE-WAITING")


def pen_held_set_excluded():
    fx = Fixture()
    fx.set_drive({
        PEN_IN: [item("ARCH-000107-PACKAGE.txt"),
                 item("ARCH-000114-PACKAGE.txt")],
        PEN_OUT: [],
    })
    expect(fx, fx.run(), "pen", "NO-WORK-WAITING")


def pen_disposed_set_excluded():
    fx = Fixture()
    fx.set_drive({
        PEN_IN: [item("ARCH-000089-PACKAGE.txt"),
                 item("ARCH-000104-PACKAGE.txt")],
        PEN_OUT: [],
    })
    expect(fx, fx.run(), "pen", "NO-WORK-WAITING")


def pen_drive_failure_unknown():
    fx = Fixture()
    fx.set_drive({}, fail=True)
    expect(fx, fx.run(), "pen", "UNKNOWN")


# ---------------- API stations ----------------

def audits_waiting(fx, grok_age=None, groq_age=None, cami_age=None):
    write(os.path.join(fx.audits, "grok-round1-findings.txt"), "findings",
          age=timedelta(hours=10))
    for name, age in (("grok-g1.txt", grok_age), ("groq-r1.md", groq_age),
                      ("cami-r1.txt", cami_age)):
        if age is not None:
            write(os.path.join(fx.audits, name), "x", age=age)


def agents_cap(fx, pct):
    write(fx.agents, json.dumps({"rows": [
        {"agent": "grok", "cap_pct": pct},
        {"agent": "Rex", "cap_pct": 42.0}]}))


def grok_idle_stale():
    fx = Fixture()
    audits_waiting(fx, grok_age=timedelta(hours=8))
    agents_cap(fx, 90.0)
    expect(fx, fx.run(), "grok", "IDLE-WHILE-WAITING")


def grok_idle_by_pace():
    fx = Fixture()
    audits_waiting(fx, grok_age=timedelta(hours=1))
    agents_cap(fx, 5.0)  # day 28: projected month-end ~5% of the cap
    expect(fx, fx.run(), "grok", "IDLE-WHILE-WAITING")


def grok_working_on_pace():
    fx = Fixture()
    audits_waiting(fx, grok_age=timedelta(hours=1))
    agents_cap(fx, 90.0)  # projected ~97% — spending hard toward the cap
    expect(fx, fx.run(), "grok", "WORKING")


def grok_no_work():
    fx = Fixture()  # no findings file -> nothing waiting
    expect(fx, fx.run(), "grok", "NO-WORK-WAITING")


def groq_idle_loop_waiting():
    fx = Fixture()
    audits_waiting(fx, groq_age=timedelta(hours=9))
    expect(fx, fx.run(), "groq", "IDLE-WHILE-WAITING")


def groq_working_recent():
    fx = Fixture()
    audits_waiting(fx, groq_age=timedelta(minutes=30))
    expect(fx, fx.run(), "groq", "WORKING")


def cami_idle_loop_waiting():
    fx = Fixture()
    audits_waiting(fx, cami_age=timedelta(hours=9))
    expect(fx, fx.run(), "cami", "IDLE-WHILE-WAITING")


def cami_working_via_courier_result():
    fx = Fixture()
    audits_waiting(fx, cami_age=timedelta(hours=9))
    fx.set_drive({COU_OUT: [item("RESULT__FOR-CAMI__JOB0__2026-11-28.txt",
                                  NOW - timedelta(hours=1))]})
    expect(fx, fx.run(), "cami", "WORKING")


def api_unknown_when_audits_missing():
    fx = Fixture()
    fx.audits = os.path.join(fx.dir, "no-such-dir")
    out = fx.run()
    expect(fx, out, "grok", "UNKNOWN")
    expect(fx, out, "groq", "UNKNOWN")
    expect(fx, out, "cami", "UNKNOWN")


CASES = [
    ("ymfm_working", ymfm_working),
    ("ymfm_idle_starved_actuates", ymfm_idle_starved_actuates),
    ("ymfm_idle_not_starved", ymfm_idle_not_starved),
    ("ymfm_gate_bound_is_working", ymfm_gate_bound_is_working),
    ("ymfm_no_work", ymfm_no_work),
    ("ymfm_stale_unknown", ymfm_stale_unknown),
    ("ymfm_door_down_stale_mirror_unknown", ymfm_door_down_stale_mirror_unknown),
    ("ymfm_door_down_fresh_mirror_working", ymfm_door_down_fresh_mirror_working),
    ("flare_working", flare_working),
    ("flare_idle_while_node_active", flare_idle_while_node_active),
    ("flare_quiet_fleet", flare_quiet_fleet),
    ("flare_missing_log_unknown", flare_missing_log_unknown),
    ("pen_working_recent_return", pen_working_recent_return),
    ("pen_idle_no_recent_return", pen_idle_no_recent_return),
    ("pen_held_set_excluded", pen_held_set_excluded),
    ("pen_disposed_set_excluded", pen_disposed_set_excluded),
    ("pen_drive_failure_unknown", pen_drive_failure_unknown),
    ("grok_idle_stale", grok_idle_stale),
    ("grok_idle_by_pace", grok_idle_by_pace),
    ("grok_working_on_pace", grok_working_on_pace),
    ("grok_no_work", grok_no_work),
    ("groq_idle_loop_waiting", groq_idle_loop_waiting),
    ("groq_working_recent", groq_working_recent),
    ("cami_idle_loop_waiting", cami_idle_loop_waiting),
    ("cami_working_via_courier_result", cami_working_via_courier_result),
    ("api_unknown_when_audits_missing", api_unknown_when_audits_missing),
]


def main():
    for name, fn in CASES:
        case(name, fn)
    passed = sum(1 for _, r, _ in RESULTS if r == "PASS")
    lines = ["WARP SENTINEL BATTERY — %d cases" % len(RESULTS), ""]
    for name, result, detail in RESULTS:
        lines.append("%-42s %s%s" % (name, result,
                                     (" — " + detail) if detail else ""))
    lines += ["", "TOTAL: %d/%d PASS" % (passed, len(RESULTS))]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "RESULTS.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
