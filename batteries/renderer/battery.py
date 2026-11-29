import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TS = os.path.normpath(os.path.join(HERE, ".."))
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

item = {"arch_id": "JOB-FIXTURE-001", "subject": "Fixture item",
        "kind": "check", "route": "bus-local", "risk": "R0",
        "sections": {"prerequisite": "none",
                     "body": "Verify the fixture envelope.",
                     "return": "a one-line verdict",
                     "boundaries": "fixture only"}}
tmp = tempfile.mkdtemp()
ipath = os.path.join(tmp, "item.json"); json.dump(item, open(ipath, "w"))
rex = subprocess.run([sys.executable, os.path.join(HERE, "render.py"), ipath, "--rex"],
                     capture_output=True, text=True).stdout
rexpath = os.path.join(tmp, "JOB-FIXTURE-001-PACKAGE.txt"); open(rexpath, "w", newline="\n").write(rex)
g = subprocess.run([sys.executable, os.path.join(TS, "packaging", "pipeline_gate.py"), rexpath],
                   capture_output=True, text=True)
check("Rex-form passes the pipeline gate", g.returncode == 0)
f = subprocess.run([sys.executable, os.path.join(TS, "fingerprint-gate", "fingerprint_scan.py"), rexpath],
                   capture_output=True, text=True)
check("Rex-form is fingerprint-clean", f.returncode == 0)
outdir = os.path.join(tmp, "JOB-FIXTURE-001")
subprocess.run([sys.executable, os.path.join(HERE, "render.py"), ipath, "--sys", outdir], check=True)
v = subprocess.run([sys.executable, os.path.join(TS, "validator", "validate_package.py"), "package", outdir],
                   capture_output=True, text=True)
check("system-form passes the validator", v.returncode == 0)
check("both forms carry the same subject",
      "Fixture item" in rex and json.load(open(os.path.join(outdir, "package.json")))["payload"]["subject"] == "Fixture item")
print(f"BATTERY: {4-len(fails)}/4")
sys.exit(1 if fails else 0)
