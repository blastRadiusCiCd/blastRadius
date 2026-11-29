import datetime, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import watch_returns as W

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

tmp = tempfile.mkdtemp()
state, log = os.path.join(tmp, "seen.json"), os.path.join(tmp, "log.tsv")
new1 = W.main(state, log)
check("first run records the known returns (>=6)", len(new1) >= 6)
check("076 RESULT recorded", any("ARCH-000076" in ln and "RESULT" in ln for ln in new1))
check("072 proofs bundle recorded", any("ARCH-000072" in ln for ln in new1))
new2 = W.main(state, log)
check("second run is idempotent (0 new)", len(new2) == 0)

# Liveness flag: synthetic listings, no network. now is fixed;
# heartbeat names carry their own timestamps.
NOW = datetime.datetime(2026, 11, 28, 6, 30, 0,
                        tzinfo=datetime.timezone.utc)
fresh = [{"name": "INTAKE-ALIVE-2026-11-28T06:25:00Z.txt"},
         {"name": "ARCH-000084-RESULT.json"}]
st, age, nm = W.heartbeat_status(fresh, NOW)
check("fresh heartbeat reads LIVE", st == "LIVE" and age == 5.0)
old = [{"name": "INTAKE-ALIVE-2026-11-28T05:00:00Z.txt"}]
st, age, nm = W.heartbeat_status(old, NOW)
check("90-minute-old heartbeat reads STALE", st == "STALE" and age == 90.0)
none = [{"name": "ARCH-000084-RESULT.json"}]
st, age, nm = W.heartbeat_status(none, NOW)
check("no heartbeat reads NO-HEARTBEAT", st == "NO-HEARTBEAT" and age is None)
mixed = [{"name": "INTAKE-ALIVE-2026-11-28T05:00:00Z.txt"},
         {"name": "INTAKE-ALIVE-2026-11-28T06:28:00Z.txt"}]
st, age, nm = W.heartbeat_status(mixed, NOW)
check("newest heartbeat wins", st == "LIVE" and age == 2.0)

print(f"BATTERY: {8-len(fails)}/8")
sys.exit(1 if fails else 0)
