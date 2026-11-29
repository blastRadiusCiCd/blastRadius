import json, os, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pack_factory as P

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

tmp = tempfile.mkdtemp()
zp, n = P.pack(os.path.join(tmp, "factory-sync.zip"))
check("pack produces a bundle with the factory set (>=15 files)", n >= 15)
ok, msg = P.verify(zp, os.path.join(tmp, "extract"))
check("extracted set verifies: pins + every battery green", ok)
if not ok: print("  detail:", msg)
scratch = os.path.join(tmp, "tamper")
with zipfile.ZipFile(zp) as z: z.extractall(scratch)
victim = os.path.join(scratch, "validator", "validate_package.py")
data = open(victim, "rb").read()
open(victim, "wb").write(data[:-1] + b"X")
ok2, _ = P.verify_pins(scratch)
check("a one-byte tamper fails the pin check", not ok2)

# --- destination whitelist (Robb directive 2026-11-27, ARCH-000084 lesson) ---
# (a) the default (work) bundle excludes laptop-node, and records the exclusion
with zipfile.ZipFile(zp) as z: names = z.namelist()
drec = json.loads(open(os.path.join(tmp, "extract", "destination.json")).read()) \
    if os.path.isfile(os.path.join(tmp, "extract", "destination.json")) else {}
check("work bundle excludes laptop-node and records it in destination.json",
      not any(nm.startswith("laptop-node/") for nm in names)
      and drec.get("destination") == "work"
      and any(e["id"] == "laptop_kit" for e in drec.get("excluded", [])))
# (b) a home-node bundle may include laptop-node
zp_h, _ = P.pack(os.path.join(tmp, "factory-sync-home.zip"), "home-node")
with zipfile.ZipFile(zp_h) as z: names_h = z.namelist()
check("home-node bundle may include laptop-node",
      any(nm.startswith("laptop-node/") for nm in names_h))
# (c) an unwhitelisted item is excluded with a report, and a missing
#     whitelist fails loud - never silently included
fake = {"branches": {"x": [
    {"id": "phone_only_tool", "tool": "phoneonly/tool.py", "destinations": ["phone"]},
    {"id": "unseeded_tool", "tool": "unseeded/tool.py"},
]}}
inc, exc = P.whitelist_decisions({"branches": {"x": [fake["branches"]["x"][0]]}}, "work")
loud_missing = False
try:
    P.whitelist_decisions(fake, "work")
except ValueError:
    loud_missing = True
check("unwhitelisted item excluded with a reported reason; missing whitelist fails loud",
      inc == [] and len(exc) == 1 and "not whitelisted" in exc[0]["reason"] and loud_missing)

print(f"BATTERY: {6-len(fails)}/6")
sys.exit(1 if fails else 0)
