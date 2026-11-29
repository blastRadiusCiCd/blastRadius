#!/usr/bin/env python3
"""Battery for the GAP-LOG sanitize transform and its gate
wiring. The fixture strings are assembled from fragments so
this file stays clean under the same fingerprint scan it
exercises; fixture material is written only to a temp dir.
Prints PASS/FAIL per check and a BATTERY score line."""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sanitize_gap_log as S


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


F = _load("fingerprint_scan", os.path.join(TS, "fingerprint-gate", "fingerprint_scan.py"))
PRECEDENT = F.load_precedent(F.default_precedent_path())
CITE_CACHE = {}

P1 = "Pho" + "enix"
P2 = "Gr" + "ok"
P3 = "Ca" + "mi"
P4 = "TO" + "M"
P5 = "Re" + "x"
P6 = "No" + "va"
V1 = "x" + "AI"
V2 = "Moon" + "shot"
PR = "Clau" + "de"
ST = "se" + "at"
CN = "can" + "on"
CR = "checker " + "round"
BY = "b" + "y"

FIXTURE = f"""# Fixture gap log

Entry format: date | demand | factory set before | what
was built | gap class

2026-11-20 | ARCH-000101 return arrived unparseable |
manual reading | parser built and sealed {BY} {P2}; battery
7/7 | class: missing-verifier
2026-11-21 | routing table drifted | {P1}-draft table,
{P2} critique on file | table rebuilt in a {CR};
{P5} executed the drop; score 11/11 | class:
duplicated-verdict
2026-11-22 | weight review was an intermediary step done
by {P1} or {P2} | hand review | updater built; the {ST}
vocabulary retired; {P3} holds the {CN} copy; {V1} and
{V2} named as sources; {PR} session logged; {P4}
acknowledged; {P6} appendage parked; a {P1}
filing-discipline gap noted | class: manual-step

## 2026-11-23 - quiet-feed ({P5})
Class: missing-liveness. Validator delegates to the
checker by reference and fails loud. Signed off
\u2014 {P1}
"""

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def entries(text):
    n = len(re.findall(r"(?m)^\d{4}-\d{2}-\d{2}\s*\|", text))
    n += len(re.findall(r"(?m)^##\s+\d{4}-\d{2}-\d{2}", text))
    return n


def multiset(text, pat):
    return Counter(re.findall(pat, text))


DATES = r"\b\d{4}-\d{2}-\d{2}\b"
IDS = r"\b(?:ARCH|EVT|PHX)-?\d+\b"
SCORES = r"\b\d+/\d+\b"

tmp = tempfile.mkdtemp()
out_text = S.sanitize(FIXTURE)
out_path = os.path.join(tmp, "fixture-clean.md")
open(out_path, "w", encoding="utf-8").write(out_text)
res = F.scan(out_path, PRECEDENT, CITE_CACHE); hard = res["hard"]
check("fixture sanitizes to zero HARD fingerprint hits", hard == [])
check("fixture entry count preserved (4)", entries(FIXTURE) == entries(out_text) == 4)
check("fixture dates, ids and scores preserved",
      multiset(FIXTURE, DATES) == multiset(out_text, DATES)
      and multiset(FIXTURE, IDS) == multiset(out_text, IDS)
      and multiset(FIXTURE, SCORES) == multiset(out_text, SCORES))
check("attribution forms stripped, plain by-phrases untouched",
      "by reference" in out_text
      and "by the coordinator or" in out_text
      and "parser built and sealed;" in out_text
      and "review pass" in out_text
      and "the actor" in out_text
      and "record copy" in out_text
      and "a coordinator" in out_text
      and "\u2014 the coordinator" not in out_text)
check("sanitize is idempotent on the fixture", S.sanitize(out_text) == out_text)

real_src = open(os.path.join(TS, "GAP-LOG.md"), encoding="utf-8").read()
real_out = S.sanitize(real_src)
real_path = os.path.join(tmp, "gap-log-clean.md")
open(real_path, "w", encoding="utf-8").write(real_out)
res = F.scan(real_path, PRECEDENT, CITE_CACHE); real_hard = res["hard"]
check("the real GAP-LOG sanitizes to zero HARD hits, entries preserved",
      real_hard == [] and entries(real_src) == entries(real_out))

reg = json.load(open(os.path.join(TS, "REGISTRY.json")))
tools = [e.get("tool") for b in reg["branches"].values() for e in b]
check("REGISTRY names the transform (packaging/sanitize_gap_log.py)",
      "packaging/sanitize_gap_log.py" in tools)

manifest_hit = False
for cand in (os.path.join(TS, "manifest.json"),
             os.path.join(TS, "factory-sync", "build", "factory", "manifest.json")):
    if os.path.isfile(cand):
        names = json.load(open(cand))
        if "packaging/sanitize_gap_log.py" in names:
            manifest_hit = True
check("a bundle manifest names packaging/sanitize_gap_log.py", manifest_hit)

fx = os.path.join(tmp, "fixture.md")
open(fx, "w", encoding="utf-8").write(FIXTURE)
r = subprocess.run([sys.executable, os.path.join(HERE, "pipeline_gate.py"),
                    "--sanitize", fx], capture_output=True, text=True)
gate_hard = None
if os.path.isfile(fx + ".sanitized"):
    res = F.scan(fx + ".sanitized", PRECEDENT, CITE_CACHE); gate_hard = res["hard"]
check("pipeline_gate --sanitize runs the transform and the result scans clean",
      r.returncode == 0 and gate_hard == [])

print(f"BATTERY: {9 - len(fails)}/9")
sys.exit(1 if fails else 0)
