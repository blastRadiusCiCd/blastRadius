#!/usr/bin/env python3
"""Battery for friction_pass.py. Stdlib only, $0, fixture logs only."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "friction_pass.py")
FIX = os.path.join(HERE, "fixtures")
results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def run_pass(sources, out):
    return subprocess.run(
        [sys.executable, TOOL, "--sources", *sources, "--out", out],
        capture_output=True, text=True)


def read_flags(out):
    with open(out, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


spec = importlib.util.spec_from_file_location("friction_pass", TOOL)
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)

tmp = tempfile.mkdtemp(prefix="friction-battery-")
out = os.path.join(tmp, "flags.jsonl")
sources = [os.path.join(FIX, "defect-log.md"),
           os.path.join(FIX, "kick-log.md")]

r = run_pass(sources, out)
check("pass exits 0 on fixture sources", r.returncode == 0, r.stderr.strip()[:80])
flags = read_flags(out) if os.path.exists(out) else []
check("flags extracted (deduped events)", len(flags) >= 4, f"got {len(flags)}")

signals = {f["signal"] for f in flags}
for want in ("repeated_instruction", "idle_capacity_notice",
             "operator_originated_mechanism", "operator_monitoring_duty"):
    check(f"signal hit: {want}", want in signals)

check("every flag carries a citation (source+date+quote)",
      all(f.get("source") and f.get("ts") and f.get("quote") for f in flags))
check("every flag is a candidate, not an assertion",
      all(f.get("status", "").startswith("candidate") for f in flags))
check("every flag names a preventing mechanism",
      all(f.get("mechanism_that_would_have_prevented_it") for f in flags))

# --- taxonomy consistency: one ontology, six first-class classes ---
check("taxonomy: exactly the six design classes F1-F6",
      set(fp.TAXONOMY.keys()) == {"F1", "F2", "F3", "F4", "F5", "F6"}
      and set(fp.TAXONOMY.values()) == {s for s, _, _ in fp.SIGNALS})
check("taxonomy: every emitted signal is in the taxonomy",
      all(f["signal"] in fp.TAXONOMY.values() for f in flags))
check("taxonomy: F5/F6 are first-class (monitoring duty, correction)",
      fp.TAXONOMY["F5"] == "operator_monitoring_duty"
      and fp.TAXONOMY["F6"] == "operator_correction")
check("taxonomy: every flag carries its class code",
      all(f.get("class") == fp.SIGNAL_TO_CLASS[f["signal"]] for f in flags))

# --- dedup signature: normalized (window + actor + class) ---
check("dedup signature format is window|actor|class",
      all(f.get("dedup_signature") ==
          f'{f["ts"][:10]}|operator|{f["signal"]}' for f in flags))
sigs = [f["dedup_signature"] for f in flags]
check("dedup: no two flags share a signature", len(sigs) == len(set(sigs)))
check("dedup: signature is not source-line identity",
      all("friction_key" in f and f["friction_key"] == f["dedup_signature"]
          for f in flags))
# same moment cited on many lines collapses to ONE event, citations grow
multi = [f for f in flags if f["signal"] == "operator_monitoring_duty"]
check("dedup: monitoring-duty lines collapse to one deduped event",
      len(multi) == 1 and multi[0]["citation_count"] >= 2,
      f"events={len(multi)} citations={multi[0]['citation_count'] if multi else 0}")

# --- recurrence: deduped events in the open window, not labels ---
counts = fp.class_window_counts(flags)
label_total = sum(f["citation_count"] for f in flags)
check("recurrence counts deduped events, not labels/citations",
      sum(counts.values()) == len(flags) and label_total > len(flags),
      f"events={len(flags)} citations={label_total}")
check("recurrence: each flag contributes exactly one event",
      all(f["recurrence_count"] == 1 for f in flags))

# --- drop suppression machinery ---
dropped = {"status": "dropped", "signal": "repeated_instruction",
           "window_event_count_at_drop": 2}
check("drop suppression: suppressed at/below drop-time window count",
      fp.is_suppressed(dropped, {"repeated_instruction": 2}))
check("drop suppression: new in-window event lifts suppression",
      not fp.is_suppressed(dropped, {"repeated_instruction": 3}))
check("drop suppression: operator reopen lifts suppression",
      not fp.is_suppressed({**dropped, "reopened_by_operator": True},
                            {"repeated_instruction": 2}))
check("drop suppression: non-dropped proposals are never suppressed",
      not fp.is_suppressed({"status": "flagged",
                            "signal": "repeated_instruction"},
                           {"repeated_instruction": 0}))

# dedup: a second identical pass appends nothing
before = len(flags)
r2 = run_pass(sources, out)
after = read_flags(out)
check("dedup: second pass appends 0", r2.returncode == 0 and len(after) == before,
      f"before={before} after={len(after)}")

# absent source handling: missing file is skipped, pass still succeeds
out2 = os.path.join(tmp, "flags2.jsonl")
r3 = run_pass([os.path.join(FIX, "does-not-exist.md"),
               os.path.join(FIX, "kick-log.md")], out2)
check("absent source skipped, exit 0", r3.returncode == 0 and "absent" in r3.stderr)
check("absent source: surviving source still yields flags",
      os.path.exists(out2) and len(read_flags(out2)) >= 1)

# all sources absent: no crash, no output file required
out3 = os.path.join(tmp, "flags3.jsonl")
r4 = run_pass([os.path.join(FIX, "nope.md")], out3)
check("all sources absent: exit 0, zero flags",
      r4.returncode == 0 and (not os.path.exists(out3) or read_flags(out3) == []))

# --- bounds: a work-system path is REJECTED, not parsed ---
ws_dir = os.path.join(tmp, "work-system")
os.makedirs(ws_dir, exist_ok=True)
ws_file = os.path.join(ws_dir, "sgs-reporting-secret.md")
with open(ws_file, "w", encoding="utf-8") as f:
    f.write("## 2026-11-28\nRobb: \"said this so many times\" - "
            "repeatedly re-stated, idle capacity everywhere\n")
out4 = os.path.join(tmp, "flags4.jsonl")
r5 = run_pass([ws_file], out4)
check("work-system source rejected: non-zero exit (2)",
      r5.returncode == 2, f"exit={r5.returncode}")
check("work-system source rejected: REJECTED reported",
      "REJECTED" in r5.stderr)
check("work-system source rejected: not parsed (zero flags)",
      not os.path.exists(out4) or read_flags(out4) == [])
check("work-system path detector catches windows + marker paths",
      fp.is_work_system_path(r"C:\Users\rsutter1\Documents\log.md")
      and fp.is_work_system_path(ws_file)
      and not fp.is_work_system_path(os.path.join(FIX, "kick-log.md")))

passed = sum(1 for _, ok, _ in results if ok)
total = len(results)
print(f"\n{passed}/{total} PASS")
sys.exit(0 if passed == total else 1)
