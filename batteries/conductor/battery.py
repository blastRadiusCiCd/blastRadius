import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TS = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TS, "renderer"))
import conductor as C, render as R

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

tmp = tempfile.mkdtemp()
log = os.path.join(tmp, "events.log")
stage = os.path.join(tmp, "stage")
item = {"arch_id": "JOB-COND-001", "subject": "Conductor fixture",
        "kind": "check", "route": "bus-local", "risk": "R0",
        "sections": {"prerequisite": "none", "body": "Do the fixture thing.",
                     "return": "a one-line verdict", "boundaries": "fixture only"}}
good = os.path.join(tmp, "JOB-COND-001"); R.sys_form(item, good)
baditem = dict(item); badenv = json.load(open(os.path.join(good, "package.json")))
badenv["risk"] = "R9"; bad = os.path.join(tmp, "JOB-BAD-001"); os.makedirs(bad)
json.dump(badenv, open(os.path.join(bad, "package.json"), "w"))

ev = C.conduct({"id": "j1", "kind": "check", "route": "bus-local", "risk": "R0", "target": good}, stage, log)
check("light check fires the validator, verdict true", ev["action"] == "FIRED" and ev["verdict"] is True)
ev = C.conduct({"id": "j2", "kind": "check", "route": "bus-local", "risk": "R0", "target": bad}, stage, log)
check("broken envelope fires the validator, verdict false", ev["action"] == "FIRED" and ev["verdict"] is False)
ditem = dict(item); ditem["arch_id"] = "ARCH-900001"
ev = C.conduct({"id": "j3", "kind": "directive", "risk": "R1", "weight": 1, "item": ditem}, stage, log)
check("unapproved directive is held at the admission gate", ev["action"] == "HELD-NO-APPROVAL" and not os.listdir(stage))
ev = C.conduct({"id": "j4", "kind": "directive", "risk": "R1", "weight": 1, "owner_approved": True, "item": ditem}, stage, log)
check("approved directive is rendered, gated, staged", ev["action"] == "STAGED" and os.path.isfile(ev["file"]))
ev = C.conduct({"id": "j5", "kind": "directive", "risk": "R2", "weight": 1, "owner_approved": True, "item": ditem}, stage, log)
check("R2 never auto-fires, approval or not", ev["action"] == "HOLD")
ev = C.conduct({"id": "j6", "kind": "code", "risk": "R1", "weight": 5, "owner_approved": True, "item": ditem}, stage, log)
check("heavy code job takes the HEAVY lane", ev["action"] == "STAGED" and ev["lane"] == "HEAVY")
check("every decision was logged", len(open(log).readlines()) == 6)
print(f"BATTERY: {7-len(fails)}/7")
sys.exit(1 if fails else 0)
