#!/usr/bin/env python3
"""Battery for the mining-track register (Imperatives Row 6).

Checks, against the live register:
  1. Every known track from state.json row 6 evidence has a row.
  2. The closed executor-usage track shows its stop reason.
  3. No track has an end date without a stop reason.
  4. No live track carries an end date or a stop reason.
  5. Field completeness: all nine fields present and non-empty
     on every row (end / stop_reason are the literal "none" on
     live rows — filled-or-marked, per the acceptance criteria).
  6. No duplicate track rows.
  7. The rendered Markdown matches the JSON source (count and
     one rendered row per track).
Sandbox behaviour checks (temp dir, live register untouched):
  8. `add` creates a row atomically (row present after add).
  9. `add` of a duplicate track is refused.
 10. `close` without a stop reason is refused.
 11. `close` with end + reason sets end and reason together.
 12. `close` of an already-closed track is refused.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
TOOL = HERE / "mining_register.py"
BASE = pathlib.Path.home() / "workspace" / "agent-system-notes" / "imperatives"

# Known tracks named in Imperatives state.json row 6 evidence (E):
# night_hammer, evaluator.py, pen_ager, runway, node bus miner,
# node vitals slope (split from the combined "node bus miner +
# vitals" phrase — two miners, two rows), bash-component mining,
# video-distillate mining, and the closed executor-usage track.
KNOWN = ["night-hammer", "evaluator", "pen-ager", "runway",
         "node-bus-miner", "node-vitals-slope",
         "bash-component-mining", "video-distillate-mining",
         "executor-usage-mining"]
FIELDS = ["track", "description", "start", "end", "finds",
          "value_score", "stop_reason", "status", "evidence_source"]

passed = failed = 0
failures = []


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        failures.append(f"{name}: {detail}")
        print(f"FAIL {name} — {detail}")


def run_tool(base, *argv):
    return subprocess.run([sys.executable, str(TOOL), "--base-dir", str(base), *argv],
                          capture_output=True, text=True)


def main():
    jpath = BASE / "MINING-REGISTER.json"
    mpath = BASE / "MINING-REGISTER.md"
    if not jpath.exists():
        print("register missing — run mining_register.py init first")
        return 1
    tracks = json.loads(jpath.read_text())["tracks"]
    by_name = {t["track"]: t for t in tracks}

    missing = [k for k in KNOWN if k not in by_name]
    check("known-tracks-all-have-rows", not missing, f"missing: {missing}")

    closed = by_name.get("executor-usage-mining", {})
    check("closed-track-shows-stop-reason",
          closed.get("status") == "closed"
          and closed.get("stop_reason") not in (None, "", "none")
          and "work system is banned" in closed.get("stop_reason", ""),
          f"row: {closed.get('status')} / {closed.get('stop_reason')}")

    bad = [t["track"] for t in tracks
           if t["end"] != "none" and t["stop_reason"] == "none"]
    check("no-end-date-without-stop-reason", not bad, f"offenders: {bad}")

    bad = [t["track"] for t in tracks if t["status"] == "live"
           and (t["end"] != "none" or t["stop_reason"] != "none")]
    check("live-tracks-have-no-end-or-reason", not bad, f"offenders: {bad}")

    bad = [f"{t.get('track','?')}:{f}" for t in tracks for f in FIELDS
           if f not in t or str(t[f]).strip() == ""]
    check("field-completeness", not bad, f"empty: {bad}")

    names = [t["track"] for t in tracks]
    check("no-duplicate-tracks", len(names) == len(set(names)),
          f"{len(names)} rows, {len(set(names))} unique")

    md = mpath.read_text() if mpath.exists() else ""
    md_rows = [ln for ln in md.splitlines() if ln.startswith("| ")][1:]  # minus header
    check("markdown-matches-json",
          len(md_rows) == len(tracks) and all(f"| {n} |" in md for n in names),
          f"md rows {len(md_rows)} vs json {len(tracks)}")

    # --- sandbox behaviour checks ---
    with tempfile.TemporaryDirectory() as td:
        sb = pathlib.Path(td)
        r = run_tool(sb, "init")
        check("sandbox-init-seeds", r.returncode == 0
              and (sb / "MINING-REGISTER.json").exists(), r.stderr.strip())
        r = run_tool(sb, "add", "--track", "test-track", "--description", "d",
                     "--start", "2026-11-28")
        rows = json.loads((sb / "MINING-REGISTER.json").read_text())["tracks"]
        row = next((t for t in rows if t["track"] == "test-track"), None)
        check("add-creates-row-atomically",
              r.returncode == 0 and row is not None and row["status"] == "live"
              and row["end"] == "none",
              f"rc={r.returncode} row={row}")
        r = run_tool(sb, "add", "--track", "test-track", "--description", "d",
                     "--start", "2026-11-28")
        check("add-duplicate-refused", r.returncode != 0, f"rc={r.returncode}")
        r = run_tool(sb, "close", "--track", "test-track", "--end", "2026-11-28")
        check("close-without-reason-refused", r.returncode != 0,
              f"rc={r.returncode} (argparse/tool must reject a reasonless close)")
        r = run_tool(sb, "close", "--track", "test-track", "--end", "2026-11-29",
                     "--reason", "test complete")
        rows = json.loads((sb / "MINING-REGISTER.json").read_text())["tracks"]
        row = next(t for t in rows if t["track"] == "test-track")
        check("close-sets-end-and-reason",
              r.returncode == 0 and row["status"] == "closed"
              and row["end"] == "2026-11-29" and row["stop_reason"] == "test complete",
              f"rc={r.returncode} row={row}")
        r = run_tool(sb, "close", "--track", "test-track", "--end", "2026-11-30",
                     "--reason", "again")
        check("close-already-closed-refused", r.returncode != 0, f"rc={r.returncode}")

    print(f"\n{passed} PASS / {failed} FAIL")
    if failures:
        print("failures:")
        for f in failures:
            print(f" - {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
