import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "logan_meter.py")
fails = []
total = [0]


def check(name, cond):
    total[0] += 1
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


tmp = tempfile.mkdtemp()
ledger = os.path.join(tmp, "usage-ledger.jsonl")


def run(*argv):
    return subprocess.run([sys.executable, TOOL, "--ledger", ledger, *argv],
                          capture_output=True, text=True)


r = run("append", "--item", "FIXTURE-A", "--units", "100",
        "--session", "repo-x/session-1", "--note", "fixture")
check("append fixture item A (100) succeeds", r.returncode == 0)
r = run("append", "--item", "FIXTURE-A", "--units", "50")
check("append fixture item A (50) succeeds", r.returncode == 0)
r = run("append", "--item", "FIXTURE-B", "--units", "25", "--note", "tokens")
check("append fixture item B (25) succeeds", r.returncode == 0)

rows = [json.loads(l) for l in open(ledger) if l.strip()]
check("ledger holds 3 rows", len(rows) == 3)
check("rows carry item/ts/units", all(
    r.get("item") and r.get("ts") and isinstance(r.get("units"), (int, float))
    for r in rows))
check("session id recorded when provided",
      rows[0].get("session") == "repo-x/session-1")

r = run("report", "--format", "json", "--pool", "200")
rep = json.loads(r.stdout)
per = {s["item"]: s["units"] for s in rep["items"]}
check("per-item totals correct (A=150, B=25)",
      per.get("FIXTURE-A") == 150 and per.get("FIXTURE-B") == 25)
check("running total is 175", rep["running_total"] == 175)
check("remaining vs pool 200 is 25", rep["remaining"] == 25)
check("not exhausted under pool 200", rep["credits_exhausted"] is False)
check("reset marker present (2026-11-30 18:00)",
      rep["credits_reset_at"].startswith("2026-11-30T18:00"))

r = run("report", "--pool", "175")
check("text report renders with items + running total",
      "FIXTURE-A" in r.stdout and "RUNNING TOTAL: 175" in r.stdout)
check("exhausted marker shows when total reaches pool",
      "CREDITS EXHAUSTED" in r.stdout)

before = open(ledger).read()
r = run("append", "--item", "FIXTURE-C", "--units", "-5")
check("negative units refused (non-zero exit)", r.returncode != 0)
check("ledger unchanged after refused append", open(ledger).read() == before)

r = run("report")
check("report works with no pool supplied",
      r.returncode == 0 and "not supplied" in r.stdout)

print(f"BATTERY: {total[0]-len(fails)}/{total[0]}")
sys.exit(1 if fails else 0)
