#!/usr/bin/env python3
"""Battery for grok-fix-empty-build-machinery. Rebuilt to exercise entry point and kill mutant insensitivity."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from machinery import (
    assemble_criteria_loaded_packet,
    materialize_with_guard,
    parse_sections,
)


failed_count: list[int] = [0]


def _fail(case_name: str, reason: str) -> None:
    print(f"CASE {case_name} FAIL must - {reason}")
    failed_count[0] += 1


def case_dispatch_completeness_strict() -> None:
    with tempfile.TemporaryDirectory() as tmpd:
        root = Path(tmpd)
        src = root / "maintenance_actor.py"
        source = 'def _backlog_has_job(x):\n    return True\ndef _subject_healthy(y):\n    return False\n'
        src.write_text(source, encoding="utf-8")
        charter = "Fix _backlog_has_job and _subject_healthy. Full source must be in the packet."
        job: dict = {"job_id": "tsb-g36r2", "history": []}
        try:
            packet = assemble_criteria_loaded_packet(job, charter, root)
            payload = str(packet)
            if ("def _backlog_has_job" in payload and "return True" in payload and
                "def _subject_healthy" in payload and "return False" in payload):
                # Test raise on unresolvable
                bad_charter = "Implement nonexistent_function_xyz123."
                try:
                    assemble_criteria_loaded_packet(job, bad_charter, root)
                    _fail("dispatch_completeness_strict", "did not raise on unresolvable charter")
                    return
                except RuntimeError as e:
                    if "nonexistent_function_xyz123" in str(e) or "Cannot resolve operative artifact" in str(e):
                        print("CASE dispatch_completeness_strict PASS must")
                        return
                    _fail("dispatch_completeness_strict", f"wrong exception: {e}")
                    return
            _fail("dispatch_completeness_strict", "verbatim source not present in packet payload")
        except Exception as e:
            _fail("dispatch_completeness_strict", f"unexpected exception {e}")


def case_decorated_markers_parse_exact() -> None:
    test_text = '**===== FILE: manifest.json =====**\n```json\n{\n "name": "the-wrench"\n}\n```\n**===== END FILE =====**\n\n**===== FILE: main.py =====**\n```python\nprint("hello from tool")\n```\n**===== END FILE =====**'
    parsed = parse_sections(test_text)
    if ("manifest.json" in parsed and "main.py" in parsed and
        "the-wrench" in parsed["manifest.json"] and
        'print("hello from tool")' in parsed["main.py"]):
        print("CASE decorated_markers_parse_exact PASS must")
    else:
        _fail("decorated_markers_parse_exact", f"parse did not yield exact sections. Got keys: {list(parsed.keys())}")


def case_guard_recall_on_refusal() -> None:
    calls: list[int] = [0]
    responses = [
        "The full source text of maintenance_actor.py is not in the packet.",
        '===== FILE: manifest.json =====\n{"name":"test-tool"}\n===== END FILE =====\n===== FILE: main.py =====\nprint("success")\n===== END FILE ====='
    ]
    def stub_caller(packet: dict[str, Any]) -> str:
        calls[0] += 1
        return responses[calls[0] - 1]
    job = {"id": "tsb-test-recall"}
    ok, msg = materialize_with_guard(job, stub_caller)
    if ok and calls[0] == 2 and "materialized after recall" in msg:
        print("CASE guard_recall_on_refusal PASS must")
    else:
        _fail("guard_recall_on_refusal", f"ok={ok}, calls={calls[0]}, msg snippet={msg[:60]}")


def case_guard_visible_failure() -> None:
    calls: list[int] = [0]
    responses = [
        "The journalist tool implementation and entry point are not provided in the packet.",
        "The exact current text of the _backlog_has_job function is not in the packet."
    ]
    def stub_caller(packet: dict[str, Any]) -> str:
        calls[0] += 1
        return responses[calls[0] - 1]
    job = {"id": "tsb-test-failure"}
    ok, msg = materialize_with_guard(job, stub_caller)
    if (not ok and calls[0] == 2 and "VISIBLE BUILD FAILURE" in msg and 
        "EMPTY-RETURN-REFUSAL" in msg):
        print("CASE guard_visible_failure PASS must")
    else:
        _fail("guard_visible_failure", f"ok={ok}, calls={calls[0]}, msg={msg[:100]}")


def case_guard_unparseable_twice() -> None:
    calls: list[int] = [0]
    long_refusal = ("This is an unparseable response that is very long and does not contain any of the required manifest.json section or the proper markers. " * 20)
    responses = [long_refusal, long_refusal]
    def stub_caller(packet: dict[str, Any]) -> str:
        calls[0] += 1
        return responses[calls[0] - 1]
    job = {"id": "tsb-unparseable"}
    ok, msg = materialize_with_guard(job, stub_caller)
    if (not ok and calls[0] == 2 and "VISIBLE BUILD FAILURE" in msg and 
        ("UNPARSEABLE-SECTIONS" in msg or "NO-MANIFEST" in msg)):
        print("CASE guard_unparseable_twice PASS must")
    else:
        _fail("guard_unparseable_twice", f"ok={ok}, calls={calls[0]}, class in msg: {'UNPARSEABLE' in msg}")


def case_entry_point_self_check() -> None:
    if os.environ.get("GROK_BATTERY_SELFTEST") == "1":
        print("CASE entry_point_self_check PASS must")
        return
    tree_dir = Path(__file__).resolve().parent
    env = os.environ.copy()
    env["GROK_BATTERY_SELFTEST"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=str(tree_dir),
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        if result.returncode != 0:
            _fail("entry_point_self_check", f"nonzero rc {result.returncode}")
            return
        stdout = result.stdout
        case_names = ["dispatch_completeness_strict", "decorated_markers_parse_exact", 
                     "guard_recall_on_refusal", "guard_visible_failure", "guard_unparseable_twice",
                     "entry_point_self_check", "mutant_always_pass_guard_dies"]
        missing = [n for n in case_names if f"CASE {n} PASS must" not in stdout]
        if not missing:
            print("CASE entry_point_self_check PASS must")
        else:
            _fail("entry_point_self_check", f"missing PASS lines for {missing}")
    except Exception as e:
        _fail("entry_point_self_check", f"subprocess error: {e}")


def case_mutant_always_pass_guard_dies() -> None:
    no_marker = "This is a long response with no file sections or manifest at all. " * 30
    parsed = parse_sections(no_marker)
    if parsed != {}:
        _fail("mutant_always_pass_guard_dies", "parse_sections should return empty for no markers")
        return
    job: dict = {"id": "mutant-killer"}
    bad_charter = "Fix the function completely_missing_function_987 that does not exist."
    raised_correctly = False
    try:
        assemble_criteria_loaded_packet(job, bad_charter)
    except RuntimeError as e:
        if "completely_missing_function_987" in str(e) or "Cannot resolve" in str(e):
            raised_correctly = True
    if not raised_correctly:
        _fail("mutant_always_pass_guard_dies", "assemble_criteria_loaded_packet did not raise for unresolvable")
        return
    calls: list[int] = [0]
    responses = [
        "The tool source is missing from this packet.",
        "Still no manifest.json provided."
    ]
    def stub_caller(p: dict) -> str:
        calls[0] += 1
        return responses[calls[0] - 1]
    ok, msg = materialize_with_guard(job, stub_caller)
    if (not ok and calls[0] == 2 and "VISIBLE BUILD FAILURE" in msg):
        print("CASE mutant_always_pass_guard_dies PASS must")
    else:
        _fail("mutant_always_pass_guard_dies", f"guard did not fail as required. ok={ok}, msg={msg[:80]}")


def run_battery() -> None:
    case_dispatch_completeness_strict()
    case_decorated_markers_parse_exact()
    case_guard_recall_on_refusal()
    case_guard_visible_failure()
    case_guard_unparseable_twice()
    case_entry_point_self_check()
    case_mutant_always_pass_guard_dies()
    print("Battery complete.")
    sys.exit(1 if failed_count[0] > 0 else 0)


if __name__ == "__main__":
    run_battery()
