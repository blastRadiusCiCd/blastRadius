#!/usr/bin/env python3
"""Conductor v1: reads REGISTRY.json and a job, decides the
route, and fires factors BY REFERENCE - it contains no
verdict logic of its own.
Routes:
  light check on the local bus -> fire the validator factor
  directive (pen-crossing)     -> render Rex-form, run the
                                  shipping gates, stage it
  heavy (weight >= 4 or code)  -> the directive lane, tagged
                                  HEAVY (top of the ladder)
Admission gate (first-class): a directive crosses only
when the job carries owner_approved=true AND both shipping
gates pass. Risk R2 never auto-fires, approval or not.
Every decision is appended to events.log as one JSON line."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TS = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(TS, "renderer"))
import render as renderer  # noqa: E402

REG = json.load(open(os.path.join(TS, "REGISTRY.json")))

def factor_tool(branch, fid):
    for e in REG["branches"][branch]:
        if e["id"] == fid:
            return os.path.join(TS, e["tool"])
    raise KeyError(fid)

def log_event(ev, log_path=None):
    log_path = log_path or os.path.join(HERE, "events.log")
    with open(log_path, "a") as fh:
        fh.write(json.dumps(ev) + "\n")

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def conduct(job, stage_dir, log_path=None):
    ev = {"id": job["id"], "kind": job["kind"], "risk": job["risk"]}
    if job["risk"] == "R2":
        ev.update(action="HOLD", reason="R2 load-bearing: never auto-fires")
    elif job["kind"] in ("check", "smoke") and job.get("route") == "bus-local":
        v = factor_tool("verification", "validator")
        r = run([sys.executable, v, "package", job["target"]])
        ev.update(action="FIRED", factor="validator", verdict=(r.returncode == 0))
    elif job["kind"] in ("directive", "code"):
        lane = "HEAVY" if (job.get("weight", 0) >= 4 or job["kind"] == "code") else "LIGHT"
        text = renderer.rex_form(job["item"])
        staged = os.path.join(stage_dir, job["item"]["arch_id"] + "-PACKAGE.txt")
        os.makedirs(stage_dir, exist_ok=True)
        with open(staged, "w", newline="\n") as fh:
            fh.write(text)
        g1 = run([sys.executable, factor_tool("shipping", "pipeline_gate"), staged])
        g2 = run([sys.executable, factor_tool("shipping", "fingerprint_scan"), staged])
        gates_ok = g1.returncode == 0 and g2.returncode == 0
        if not gates_ok:
            ev.update(action="HELD-GATES", lane=lane,
                      reason=(g1.stdout + g2.stdout).strip()[:200])
        elif not job.get("owner_approved"):
            ev.update(action="HELD-NO-APPROVAL", lane=lane,
                      reason="admission gate: no owner approval on the job")
        else:
            ev.update(action="STAGED", lane=lane, file=staged)
        if ev["action"] != "STAGED":
            os.remove(staged)
    else:
        ev.update(action="HOLD", reason="no route for this job shape")
    log_event(ev, log_path)
    return ev

if __name__ == "__main__":
    job = json.load(open(sys.argv[1]))
    print(json.dumps(conduct(job, sys.argv[2]), indent=2))
