import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

tmp = tempfile.mkdtemp()
doc = os.path.join(tmp, "doc.md")
open(doc, "w").write("| Task class | Phoenix | Grok | Cami | Builder |\n|---|---|---|---|---|\n| checks | 2 | 4 | 5 | 1 |\n")
ledger = os.path.join(tmp, "ledger.tsv")
rows = ["date_cst\tresponse_id\tpurpose\tinput_tokens\toutput_tokens\tcost_usd\tnotes"]
for i in range(6):
    rows.append(f"2026-11-27\tx{i}\tjob\t1\t1\t0.01\tPASS")
for i in range(2):
    rows.append(f"2026-11-27\ty{i}\tjob\t1\t1\t0.01\tFAILED")
open(ledger, "w").write("\n".join(rows) + "\n")
rets = os.path.join(tmp, "returns.tsv")
open(rets, "w").write("t\tARCH-1\tARCH-000001\tRESULT\ts\n" * 3 + "t\tARCH-2\tARCH-000002\tHELD_FAILED_BATTERY\ts\n")
w = os.path.join(tmp, "weights.json")
def run():
    r = subprocess.run([sys.executable, os.path.join(HERE, "update_weights.py"),
                        "--doc", doc, "--ledger", ledger, "--returns", rets,
                        "--events", os.path.join(tmp, "nope.log"), "--weights", w],
                       capture_output=True, text=True)
    return r.stdout, json.load(open(w))
out, st = run()
E = 7 / 10
expected = 0.5 * 1.0 + 0.5 * (0.5 + E)
check("Grok multiplier matches the formula on fixture evidence", abs(st["multipliers"]["Grok"]["m"] - round(expected, 4)) < 1e-9)
check("Rex counted from RESULT lines only (S=3, F=0)", st["multipliers"]["Rex"]["S"] == 3 and st["multipliers"]["Rex"]["F"] == 0)
check("no-evidence seats never move (Cami stays 1.0)", st["multipliers"]["Cami"]["m"] == 1.0)
check("effective matrix applies the multiplier", abs(st["effective"]["checks"]["Grok"] - round(min(5.0, 4 * expected), 2)) < 0.011)
out2, st2 = run()
check("second run blends progressively (moves less)", 0 < st2["multipliers"]["Grok"]["m"] - st["multipliers"]["Grok"]["m"] < st["multipliers"]["Grok"]["m"] - 1.0)
print(f"BATTERY: {5-len(fails)}/5")
sys.exit(1 if fails else 0)
