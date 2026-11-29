# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted. Do not name any person or AI system as author anywhere.
# RETARGETED 2026-11-29: DRAFT_CODE below is the code extracted from
# GRAPH-GATE-T1-DRAFT-REV2-2026-11-29.md; cases 4 and 7 corrected to REV2
# semantics. See RESULTS-REV2-2026-11-29.md beside this file.

# INTAKE ASSEMBLY 2026-11-29: DRAFT_CODE is read from the sibling
# entry file graph_tool.py (the exact bytes this battery verifies);
# all cases and assertions are unchanged from the author battery.
# The entry differs from the REV2 draft code by one docstring
# sentence only (fingerprint rework, role vocabulary); see the
# addendum in RESULTS-REV2-2026-11-29.md (backlog folder).
import tempfile
import subprocess
import json
import os
import sys
from pathlib import Path

DRAFT_CODE = (Path(__file__).parent / "graph_tool.py").read_text(encoding="utf-8")


def main():
    cases = 0
    passed = 0
    with tempfile.TemporaryDirectory() as tmpd:
        tmp = Path(tmpd)
        tool_path = tmp / "graph-tool.py"
        tool_path.write_text(DRAFT_CODE)
        constraints = {
            "constraints": [
                {"id": "gpu", "capacity": 1},
                {"id": "review", "capacity": 1}
            ]
        }
        (tmp / "constraints.json").write_text(json.dumps(constraints))

        def test_validate(content, name, expect_valid, snippet=""):
            nonlocal cases, passed
            cases += 1
            graph_path = tmp / f"{name}.jsonl"
            graph_path.write_text(content)
            try:
                res = subprocess.run(
                    [sys.executable, str(tool_path), "validate", str(graph_path)],
                    cwd=str(tmp),
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                stdout = res.stdout
                stderr = res.stderr
                output = stdout + stderr
                if expect_valid:
                    ok = (res.returncode == 0 and "VALID" in stdout)
                else:
                    ok = (res.returncode == 1 and "INVALID" in stdout and
                          (not snippet or snippet in output))
                if ok:
                    print(f"PASS {name}")
                    passed += 1
                else:
                    detail = (stdout.strip() or stderr.strip() or f"rc={res.returncode}")
                    print(f"FAIL {name}: {detail}")
            except Exception as e:
                print(f"FAIL {name}: {type(e).__name__} {e}")

        def test_ready(content, name, must_contain, must_not_contain=None):
            nonlocal cases, passed
            cases += 1
            graph_path = tmp / f"{name}.jsonl"
            graph_path.write_text(content)
            try:
                res = subprocess.run(
                    [sys.executable, str(tool_path), "ready", str(graph_path)],
                    cwd=str(tmp),
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if res.returncode != 0:
                    print(f"FAIL {name}: non-zero exit")
                    return
                out = res.stdout
                ok = all(s in out for s in must_contain)
                if must_not_contain:
                    ok = ok and not any(s in out for s in must_not_contain)
                if ok:
                    print(f"PASS {name}")
                    passed += 1
                else:
                    print(f"FAIL {name}: output did not match expectation")
            except Exception as e:
                print(f"FAIL {name}: {type(e).__name__}")

        # Case 1
        sha1 = "a" * 64
        g1 = f'''{{"id":"T001","type":"task","title":"Valid evidence","status":"done","priority":"P2","executor":"grok","evidence":{{"uri":"test.md","sha256":"{sha1}","kind":"checker-verdict","subject":"T001"}}}}\n'''
        test_validate(g1, "case1_valid_evidence", True)

        # Case 2
        g2 = '''{"id":"T002","type":"task","title":"No evidence","status":"done","priority":"P2","executor":"grok"}\n'''
        test_validate(g2, "case2_missing_evidence", False, "missing evidence")

        # Case 3
        g3 = '''{"id":"T003","type":"task","title":"Lexicon violation","status":"done","priority":"P2","executor":"grok","evidence":"done"}\n'''
        test_validate(g3, "case3_absence_lexicon", False, "absence-lexicon hard reject")

        # Case 4 (CORRECTED for REV2: the evidence gate now accepts the
        # "TO-BE-COMPUTED" backfill marker per the REV2 FIX-NOTES, so a
        # backfill artifact with that sha validates instead of failing the
        # strict 64-hex check that rejected the draft's own backfills.)
        g4 = f'''{{"id":"T004","type":"task","title":"Backfill","status":"done","priority":"P2","executor":"grok","evidence":{{"uri":"test.md","sha256":"TO-BE-COMPUTED","kind":"checker-verdict","subject":"T004"}}}}\n'''
        test_validate(g4, "case4_backfill_sha_accepted", True)

        # Case 5
        sha5 = "b" * 64
        g5 = f'''{{"id":"T005","type":"task","title":"Subject mismatch","status":"done","priority":"P2","executor":"grok","evidence":{{"uri":"t.md","sha256":"{sha5}","kind":"checker-verdict","subject":"WRONG"}}}}\n'''
        test_validate(g5, "case5_subject_mismatch", False, "subject does not match")

        # Case 6
        sha6 = "c" * 64
        g6 = f'''{{"id":"T006","type":"task","title":"Bad kind","status":"done","priority":"P2","executor":"grok","evidence":{{"uri":"t.md","sha256":"{sha6}","kind":"illegal-kind","subject":"T006"}}}}\n'''
        test_validate(g6, "case6_invalid_kind", False, "invalid kind:")

        # Case 7 (CORRECTED for REV2 rollup semantics, per the REV2
        # FIX-NOTES: depends_on runs dependent -> prerequisites; evidence
        # rolls up from prerequisites. A task may be done only when every
        # prerequisite in its depends_on list is done with valid evidence.
        # The wave-3 cases encoded the old inverted direction.)
        # Case 7a - dependent done, prerequisite not done -> BLOCKED-BY
        g7a = f'''{{"id":"P7A","type":"task","title":"Prerequisite","status":"queued","priority":"P2","executor":"grok"}}
{{"id":"D7A","type":"task","title":"Dependent","status":"done","priority":"P2","executor":"grok","depends_on":["P7A"],"evidence":{{"uri":"d.md","sha256":"{"d"*64}","kind":"checker-verdict","subject":"D7A"}}}}\n'''
        test_validate(g7a, "case7a_blocked_by_prereq_not_done", False, "BLOCKED-BY")

        # Case 7b - dependent done, prerequisite done but bad evidence -> BLOCKED-BY
        g7b = f'''{{"id":"P7B","type":"task","title":"Prerequisite","status":"done","priority":"P2","executor":"grok","evidence":"looks good"}}
{{"id":"D7B","type":"task","title":"Dependent","status":"done","priority":"P2","executor":"grok","depends_on":["P7B"],"evidence":{{"uri":"d.md","sha256":"{"e"*64}","kind":"checker-verdict","subject":"D7B"}}}}\n'''
        test_validate(g7b, "case7b_blocked_by_prereq_bad_evidence", False, "BLOCKED-BY")

        # Case 7c - prerequisite done with valid evidence, dependent still
        # queued -> VALID (this is the wave-3 review's BLOCKER scenario:
        # the old inverted rollup falsely failed this ordinary DAG shape)
        g7c = f'''{{"id":"P7C","type":"task","title":"Prerequisite","status":"done","priority":"P2","executor":"grok","evidence":{{"uri":"p.md","sha256":"{"a"*64}","kind":"checker-verdict","subject":"P7C"}}}}
{{"id":"D7C","type":"task","title":"Dependent","status":"queued","priority":"P2","executor":"grok","depends_on":["P7C"]}}\n'''
        test_validate(g7c, "case7c_done_prereq_queued_dependent_valid", True)

        # Case 8 - cycle, dangling, bad priority
        g8 = '''{"id":"C8A","type":"task","title":"CycleA","status":"queued","priority":"P1","executor":"grok","depends_on":["C8B"]}
{"id":"C8B","type":"task","title":"CycleB","status":"queued","priority":"P1","executor":"grok","depends_on":["C8A"]}
{"id":"DANGLING8","type":"task","title":"Dangling","status":"queued","priority":"P2","executor":"grok","depends_on":["NONEXISTENT"]}
{"id":"BADPRIO8","type":"task","title":"BadPrio","status":"queued","priority":"P9","executor":"grok"}
'''
        test_validate(g8, "case8_cycle_dangling_badprio", False, "cycle:")

        # Case 9+10 ready + priority inheritance + saturation
        sha_done = "f" * 64
        ready_content = f'''{{"id":"DONE9","type":"task","title":"Done dep","status":"done","priority":"P3","executor":"grok","evidence":{{"uri":"d.md","sha256":"{sha_done}","kind":"checker-verdict","subject":"DONE9"}}}}
{{"id":"READY10","type":"task","title":"Already ready","status":"ready","priority":"P1","executor":"grok"}}
{{"id":"PROMO10","type":"task","title":"Promotable normal","status":"queued","priority":"P2","executor":"grok","depends_on":["DONE9"]}}
{{"id":"BLOCKER10","type":"task","title":"Inherited P0","status":"queued","priority":"P3","executor":"grok"}}
{{"id":"HIGHP0","type":"task","title":"High prio dependent","status":"queued","priority":"P0","executor":"grok","depends_on":["BLOCKER10"]}}
{{"id":"SAT10","type":"task","title":"Saturated","status":"queued","priority":"P2","executor":"grok","depends_on":["DONE9"],"constraints":["gpu"]}}
{{"id":"CLAIMGPU","type":"task","title":"Claim gpu","status":"claimed","priority":"P1","executor":"grok","constraints":["gpu"]}}
'''
        test_ready(ready_content, "case9_10_ready_promotable_inheritance",
                   ["PROMOTABLE BLOCKER10 [P3] Inherited P0",
                    "READY READY10 [P1] Already ready",
                    "PROMOTABLE PROMO10 [P2] Promotable normal"],
                   ["SAT10", "Saturated"])

    print(f"BATTERY GRAPH-GATE: {passed}/{cases} PASS")
    sys.exit(0 if passed == cases else 1)

if __name__ == "__main__":
    main()
