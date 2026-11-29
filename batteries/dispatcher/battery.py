#!/usr/bin/env python3
"""Dispatcher battery: builds a throwaway bus, drops packages
of every class, runs one sweep, asserts the outcomes."""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DISP = os.path.join(HERE, "dispatcher.py")
STUB = os.path.join(HERE, "stub_executor.py")
BASE = {"kind": "code", "route": "pen-crossing", "risk": "R1",
        "created": "2026-11-27T18:50:00-06:00", "payload": {}}

def pkg(bus, name, arrive=True, approve=True, mutate=None, fail=False):
    d = os.path.join(bus, "inbox", name)
    os.makedirs(d)
    m = dict(BASE); m["id"] = name
    if fail: m["payload"] = {"fail": True}
    if mutate: mutate(m)
    with open(os.path.join(d, "package.json"), "w") as f:
        json.dump(m, f)
    with open(os.path.join(d, "task.txt"), "w") as f:
        f.write("task body\n" + ("APPROVED: ROBERT\n" if approve else ""))
    if arrive:
        with open(os.path.join(bus, "arrivals.log"), "a") as f:
            f.write(name + "\n")

def main():
    bus = tempfile.mkdtemp(prefix="bus-battery-")
    for d in ("inbox", "doing", "outbox", "dead"):
        os.makedirs(os.path.join(bus, d))
    pkg(bus, "GOOD-001")                                   # -> outbox
    pkg(bus, "NOAPPROVE-001", approve=False)               # -> dead
    pkg(bus, "SNEAK-001", arrive=False)                    # -> dead
    pkg(bus, "BROKEN-001", mutate=lambda m: m.pop("risk")) # -> dead
    pkg(bus, "FAILRUN-001", fail=True)                     # -> dead (rc)
    r = subprocess.run([sys.executable, DISP, "--bus", bus,
                        "--executor", STUB, "--slots", "5",
                        "--once"], capture_output=True, text=True)
    if r.returncode != 0:
        print("dispatcher crashed:", r.stdout, r.stderr); return 1
    out = set(os.listdir(os.path.join(bus, "outbox")))
    dead = set(os.listdir(os.path.join(bus, "dead")))
    checks = [
        ("GOOD-001 in outbox", "GOOD-001" in out),
        ("NOAPPROVE-001 in dead", "NOAPPROVE-001" in dead),
        ("SNEAK-001 in dead", "SNEAK-001" in dead),
        ("BROKEN-001 in dead", "BROKEN-001" in dead),
        ("FAILRUN-001 in dead", "FAILRUN-001" in dead),
        ("inbox empty", os.listdir(os.path.join(bus, "inbox")) == []),
    ]
    ack = json.load(open(os.path.join(bus, "outbox", "GOOD-001", "ack.json")))
    checks.append(("GOOD ack ok", ack["ok"] is True))
    ackd = json.load(open(os.path.join(bus, "dead", "BROKEN-001", "ack.json")))
    checks.append(("BROKEN ack names the rule", "risk" in ackd["note"]))
    events = open(os.path.join(bus, "events.log")).read()
    checks.append(("events narrate all five", events.count("|") >= 10))
    # STOP file: nothing fires
    pkg(bus, "GOOD-002")
    open(os.path.join(bus, "STOP"), "w").close()
    subprocess.run([sys.executable, DISP, "--bus", bus, "--executor", STUB, "--once"],
                   capture_output=True)
    checks.append(("STOP halts firing", os.path.exists(os.path.join(bus, "inbox", "GOOD-002"))))
    os.remove(os.path.join(bus, "STOP"))
    subprocess.run([sys.executable, DISP, "--bus", bus, "--executor", STUB, "--once"],
                   capture_output=True)
    checks.append(("resume after STOP", "GOOD-002" in set(os.listdir(os.path.join(bus, "outbox")))))
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("PASS " if ok else "FAIL ") + n)
    print(f"BATTERY: {len(checks) - len(bad)}/{len(checks)}")
    shutil.rmtree(bus, ignore_errors=True)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
