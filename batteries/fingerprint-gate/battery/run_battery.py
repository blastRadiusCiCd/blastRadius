#!/usr/bin/env python3
"""Battery for fingerprint_scan.py (scanner-completion tranche).
Runs the scanner over fixtures/ trees and checks exit codes, output
markers, and the proposals JSONL. Writes RESULTS.txt beside this file.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
SCANNER = os.path.join(HERE, "..", "fingerprint_scan.py")
PRECEDENT = os.path.normpath(os.path.join(
    HERE, "..", "..", "..", "agent-system-notes", "fleet", "registry",
    "fingerprint-precedent.json"))

RESULTS = []

def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    return cond

def run(files, extra=()):
    with tempfile.TemporaryDirectory() as td:
        props = os.path.join(td, "props.jsonl")
        cmd = [sys.executable, SCANNER, "--precedent", PRECEDENT,
               "--proposals", props] + list(extra) + list(files)
        p = subprocess.run(cmd, capture_output=True, text=True)
        rows = []
        if os.path.exists(props):
            with open(props) as f:
                rows = [json.loads(l) for l in f if l.strip()]
        return p.returncode, p.stdout + p.stderr, rows

def fx(*parts):
    return os.path.join(FIX, *parts)

# 1. Charter: clause excepted, non-clause gated word HARD, exit 1.
rc, out, _ = run([fx("tree1", "courier", "charters", "groq.md")])
check("charter-clause-excepted", "EXCEPTED" in out and "WARP FLAG" in out)
check("charter-nonclause-hard", rc == 1 and "front seat of the review car" in out)

# 2. Citation spans: verified substring skipped; laundered HARD;
#    non-citation field still scanned.
rc, out, _ = run([fx("tree2", "agent-system-notes", "proposals",
                     "friction-flags.jsonl")])
check("citation-substring-skip", "OUT-OF-SCOPE (citation-span" in out, out[:200])
check("citation-laundered-hard", rc == 1 and "  L2 [seat name: Phoenix]" in out)
check("citation-noncitation-field-hard", rc == 1 and "  L1 [seat name: Grok]" in out)

# 3. Generated records: 3-test pass on dispatch log + reservations.
rc, out, _ = run([fx("tree3", "agent-system-notes", "fleet", "queues",
                     "grok", "dispatch-log.jsonl"),
                  fx("tree3", "agent-system-notes", "fleet", "queues",
                     "grok", "reservations.jsonl")])
check("generated-record-pass", rc == 0 and "OUT-OF-SCOPE (generated-record" in out, out[:200])

# 3b. Result record: recorded output skipped, authoring key HARD.
rc, out, rows = run([fx("tree3", "agent-system-notes", "fleet", "queues",
                        "grok", "done", "X-1.result.json")])
check("generated-result-output-skip", "OUT-OF-SCOPE (generated-record" in out)
check("generated-result-authoring-hard", rc == 1 and "operator_note" in out or
      (rc == 1 and "move the" in out), out[:300])

# 3c. Unregistered class under the prefix stays HARD + proposals row
#     with basis generated-record.
rc, out, rows = run([fx("tree3", "agent-system-notes", "fleet", "queues",
                        "grok", "random-log.jsonl")])
check("generated-unregistered-hard", rc == 1)
check("generated-unregistered-proposal",
      any(r["basis"] == "generated-record" and
          r["suggested_disposition"] == "out-of-scope-generated" and
          r["exception_entry"] is None for r in rows))

# 3d. Shape-failing dispatch log (missing required keys) stays HARD.
rc, out, _ = run([fx("tree4", "agent-system-notes", "fleet", "queues",
                     "grok", "dispatch-log.jsonl")])
check("generated-shape-fail-hard", rc == 1)

# 4. Proposals: emitted on a HARD scan without --propose; grouping by
#    basis (one token, two bases = two rows); disposition mapping;
#    exception_entry only on the emitter row.
rc, out, rows = run([fx("tree5", "emitter.py"), fx("tree5", "prose.md")])
seat_rows = [r for r in rows if r["token"].lower() == "seat"]
check("proposals-emitted-on-hard", len(rows) >= 2, f"rows={len(rows)}")
check("proposals-grouping-two-bases",
      len(seat_rows) == 2 and
      {r["basis"] for r in seat_rows} == {"published-field-emitter", "authored-prose"},
      json.dumps(seat_rows)[:300])
emit = [r for r in seat_rows if r["basis"] == "published-field-emitter"]
prose = [r for r in seat_rows if r["basis"] == "authored-prose"]
check("proposals-disposition-mapping",
      emit and emit[0]["suggested_disposition"] == "emission-exception" and
      emit[0]["exception_entry"] is not None and "predicate_match" in emit[0] and
      prose and prose[0]["suggested_disposition"] == "sanitize-prose" and
      prose[0]["exception_entry"] is None)
check("proposals-ids-present", all(r.get("proposal_id") for r in rows))

# 4b. --propose forces a proposals file on a clean scan.
rc, out, rows = run([fx("tree3", "agent-system-notes", "fleet", "queues",
                        "grok", "dispatch-log.jsonl")], extra=("--propose",))
check("proposals-force-on-clean", rc == 0 and "PROPOSALS:" in out)

# 5. Emitter predicates: match for the three grants.
for name, parts in [("dispatcher", ("tree6", "fleet", "dispatcher.py")),
                    ("schemas", ("tree8", "fleet", "registry", "schemas.md")),
                    ("pacer", ("tree10", "fleet", "pacer.py"))]:
    rc, out, _ = run([fx(*parts)])
    check(f"predicate-match-{name}", rc == 0 and "EXCEPTED" in out and
          "PREDICATE-MISMATCH" not in out, out[:200])
# 5b. Mismatch: exception withheld, hits HARD, marker printed.
for name, parts in [("dispatcher", ("tree7", "fleet", "dispatcher.py")),
                    ("schemas", ("tree9", "fleet", "registry", "schemas.md")),
                    ("pacer", ("tree11", "fleet", "pacer.py"))]:
    rc, out, _ = run([fx(*parts)])
    check(f"predicate-mismatch-{name}", rc == 1 and "PREDICATE-MISMATCH" in out,
          out[:200])

# 6. Charter ROLE exception (Phase 3 appendix (i)): addressee /
#    routing-key / title / first-line-key hits in a charter file go
#    EXCEPTED; incidental prose in the same file stays HARD; the
#    same addressee-shaped line outside a charter file stays HARD.
rc, out, _ = run([fx("tree12", "courier", "charters", "groq.md")])
check("charter-role-excepted", "role-scoped charter exception" in out, out[:300])
check("charter-role-prose-hard", rc == 1 and "ordinary prose discussion" in out,
      out[:300])
rc, out, _ = run([fx("tree12", "notes", "notes.md")])
check("charter-role-path-scoped", rc == 1 and "role-scoped" not in out, out[:200])

passed = sum(1 for _, ok, _ in RESULTS if ok)
lines = [f"{'PASS' if ok else 'FAIL'}: {name}" + (f" — {d}" if (d and not ok) else "")
         for name, ok, d in RESULTS]
lines.append(f"TOTAL: {passed}/{len(RESULTS)} PASS")
with open(os.path.join(HERE, "RESULTS.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if passed == len(RESULTS) else 1)
