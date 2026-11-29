#!/usr/bin/env python3
"""Battery for watch_local.py: builds a fixture folder tree
that simulates an intake lifecycle and asserts the watcher's
state transitions at each stage.

Fixture stages:
  0  empty tree                 -> no transitions, NO-HEARTBEAT
  1  package lands in INPUT     -> UNSEEN -> FILED, feed LIVE
  2  classification sidecar     -> FILED -> CLASSIFIED
     lands in OUTPUT
  3  return bundle lands        -> CLASSIFIED -> RETURNED,
     in OUTPUT                     verdict carried into the log
  4  re-run, unchanged tree     -> zero new transitions
Plus pure-function liveness cases and a source check that the
variant carries no external-binary dependency.

Run: python battery_local.py   (exit 0 = all checks pass)
"""
import datetime, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watch_local as W

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


UTC = datetime.timezone.utc


def hb_name(dt):
    return "INTAKE-ALIVE-" + dt.strftime("%Y-%m-%dT%H:%M:%S") + ".txt"


def put(root, sub, name, text="x"):
    d = os.path.join(root, sub)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        fh.write(text)


tmp = tempfile.mkdtemp()
root = os.path.join(tmp, "mirror")
os.makedirs(os.path.join(root, "INPUT"))
os.makedirs(os.path.join(root, "OUTPUT"))
state = os.path.join(tmp, "state.json")
log = os.path.join(tmp, "transitions.tsv")
t0 = datetime.datetime(2026, 11, 28, 12, 0, 0, tzinfo=UTC)

# Stage 0: empty tree.
new = W.scan(root, state, log, now=t0)
check("stage 0: empty tree records no transitions", new == [])
st, age, _ = W.heartbeat_status([], now=t0)
check("stage 0: empty OUTPUT reads NO-HEARTBEAT",
      st == "NO-HEARTBEAT" and age is None)

# Stage 1: a package appears in INPUT; intake heartbeat is fresh.
put(root, "INPUT", "ARCH-000900-PACKAGE.txt", "package body")
put(root, "OUTPUT", hb_name(t0 - datetime.timedelta(minutes=4)), "alive")
new = W.scan(root, state, log, now=t0)
check("stage 1: package appearance records one transition",
      len(new) == 1)
check("stage 1: transition is UNSEEN -> FILED for ARCH-000900",
      len(new) == 1 and "ARCH-000900" in new[0]
      and "UNSEEN" in new[0] and "FILED" in new[0])
st, age, _ = W.heartbeat_status(os.listdir(os.path.join(root, "OUTPUT")),
                                now=t0)
check("stage 1: 4-minute-old heartbeat reads LIVE",
      st == "LIVE" and age == 4.0)

# Stage 2: the classification sidecar appears in OUTPUT.
put(root, "OUTPUT", "CLASSIFIED-DIRECTIVE_PACKAGE-ARCH-000900.json",
    json.dumps({"arch": "ARCH-000900",
                "classification": "DIRECTIVE_PACKAGE"}))
new = W.scan(root, state, log, now=t0)
check("stage 2: sidecar records FILED -> CLASSIFIED",
      len(new) == 1 and "FILED" in new[0] and "CLASSIFIED" in new[0])
check("stage 2: classification value carried into the log line",
      len(new) == 1 and "DIRECTIVE_PACKAGE" in new[0])

# Stage 3: the return bundle appears in OUTPUT.
put(root, "OUTPUT", "ARCH-000900-RESULT.json",
    json.dumps({"arch": "ARCH-000900", "return_type": "RESULT",
                "verdict": "RETURN_VERIFIED"}))
new = W.scan(root, state, log, now=t0)
check("stage 3: return records CLASSIFIED -> RETURNED",
      len(new) == 1 and "CLASSIFIED" in new[0] and "RETURNED" in new[0])
check("stage 3: verdict carried into the log line",
      len(new) == 1 and "RETURN_VERIFIED" in new[0])

# Stage 4: re-run over the unchanged tree is idempotent.
new = W.scan(root, state, log, now=t0)
check("stage 4: unchanged tree records zero new transitions", new == [])
saved = json.load(open(state))
check("stage 4: persisted state holds ARCH-000900 at RETURNED",
      saved.get("ARCH-000900", {}).get("state") == "RETURNED")
lines = open(log, encoding="utf-8").read().strip().split("\n")
check("log holds exactly the 3 lifecycle transitions", len(lines) == 3)

# A second package mid-lifecycle does not disturb the first.
put(root, "INPUT", "ARCH-000901-PACKAGE.txt", "package body")
new = W.scan(root, state, log, now=t0)
check("second package files independently",
      len(new) == 1 and "ARCH-000901" in new[0] and "FILED" in new[0])

# Liveness edge cases (pure function, synthetic name lists).
st, age, _ = W.heartbeat_status(
    [hb_name(t0 - datetime.timedelta(minutes=90))], now=t0)
check("90-minute-old heartbeat reads STALE",
      st == "STALE" and age == 90.0)
st, age, _ = W.heartbeat_status(
    [hb_name(t0 - datetime.timedelta(minutes=90)),
     hb_name(t0 - datetime.timedelta(minutes=2))], now=t0)
check("newest heartbeat wins", st == "LIVE" and age == 2.0)

# The variant must not depend on any external binary: no
# subprocess use and no reference to the drive CLI anywhere.
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "watch_local.py"), encoding="utf-8").read()
check("variant source has no subprocess / external CLI dependency",
      "subprocess" not in src and "hatch_gws_cli" not in src
      and "os.system" not in src and "Popen" not in src)

total = 16
print(f"BATTERY: {total - len(fails)}/{total}")
sys.exit(1 if fails else 0)
