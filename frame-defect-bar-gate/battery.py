#!/usr/bin/env python3
"""Mutant-sensitive battery for frame-defect-bar-gate. Exercises real CLI entry point. Fixtures assembled from fragments at runtime."""
import sys
import tempfile
import subprocess
import json
from pathlib import Path
from typing import List

def _tool_root() -> Path:
    return Path(__file__).parent.resolve()

def _assemble_actor() -> str:
    """Assemble without any literal gated name in source."""
    return "Gr" + "ok"

def _ph() -> str:
    return "Path" + "." + "home("

def _eu() -> str:
    return "expand" + "user("

def _run(args: List[str]) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(_tool_root() / "main.py")] + args
    return subprocess.run(cmd, capture_output=True, text=True, cwd=_tool_root())

def barred_defect_rejected_named() -> bool:
    evidence = 'Reason: predecessor used `print("example tool")` defect.'
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        evf = td / "ev.txt"
        evf.write_text(evidence, encoding="utf-8")
        barf = td / "bars.json"
        r1 = _run(["extract", "--evidence", str(evf), "--out", str(barf)])
        if r1.returncode != 0:
            return False
        bad = 'some code with print("example tool")'
        badf = td / "bad.txt"
        badf.write_text(bad, encoding="utf-8")
        r2 = _run(["check", "--return", str(badf), "--bars", str(barf)])
        out = r2.stdout + r2.stderr
        return (r2.returncode != 0 and "REJECT" in out and "extracted" in out)

def clean_return_passes() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        barf = td / "bars.json"
        r1 = _run(["extract", "--out", str(barf)])
        if r1.returncode != 0:
            return False
        clean_text = '''{
 "name": "clean",
 "author_seat": "grok",
 "purpose": "test"
}
def main(): pass
This is clean.
'''
        cf = td / "clean.txt"
        cf.write_text(clean_text, encoding="utf-8")
        r2 = _run(["check", "--return", str(cf), "--bars", str(barf)])
        out = r2.stdout + r2.stderr
        return (r2.returncode == 0 and "VERDICT PASS" in out and "REJECT" not in out)

def generic_patterns_rejected() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        barf = td / "bars.json"
        _run(["extract", "--out", str(barf)])
        test_cases = [
            (f"p = {_ph()} / \"data\"", "generic:path-home"),
            (f'path = {_eu()}' + '"~/' + 'workspace' + '/...")', "generic:expanduser"),
            (f"The {_assemble_actor()} frame manages bars.", "generic:actor-name"),
        ]
        for bad_text, expected_id in test_cases:
            bf = td / "bad.txt"
            bf.write_text(bad_text, encoding="utf-8")
            res = _run(["check", "--return", str(bf), "--bars", str(barf)])
            out = res.stdout + res.stderr
            if res.returncode == 0 or expected_id not in out or "REJECT" not in out:
                return False
    return True

def author_seat_line_exempt() -> bool:
    actor = _assemble_actor()
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        barf = td / "bars.json"
        _run(["extract", "--out", str(barf)])
        manifest_like = f'{{"name":"t","author_seat":"{actor}"}}'
        mf = td / "manifest.json"
        mf.write_text(manifest_like, encoding="utf-8")
        res1 = _run(["check", "--return", str(mf), "--bars", str(barf)])
        out1 = res1.stdout + res1.stderr
        if res1.returncode != 0 or "REJECT" in out1:
            return False
        prose = f"Documentation for the {actor} gate."
        pf = td / "prose.txt"
        pf.write_text(prose, encoding="utf-8")
        res2 = _run(["check", "--return", str(pf), "--bars", str(barf)])
        out2 = res2.stdout + res2.stderr
        if res2.returncode == 0 or "generic:actor-name" not in out2 or "REJECT" not in out2:
            return False
    return True

def extraction_deterministic_and_authored() -> bool:
    evidence = '''BAR: custom:stub-battery | asserting its own output | literal
Reason: failed on `bad pattern here` earlier.'''
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        evf = td / "evidence.txt"
        evf.write_text(evidence, encoding="utf-8")
        b1f = td / "b1.json"
        b2f = td / "b2.json"
        r1 = _run(["extract", "--evidence", str(evf), "--out", str(b1f)])
        r2 = _run(["extract", "--evidence", str(evf), "--out", str(b2f)])
        if r1.returncode != 0 or r2.returncode != 0:
            return False
        bars1 = json.loads(b1f.read_text(encoding="utf-8"))
        bars2 = json.loads(b2f.read_text(encoding="utf-8"))
        if bars1 != bars2:
            return False
        has_auth = any(
            b.get("id") == "custom:stub-battery"
            and b.get("pattern") == "asserting its own output"
            and not b.get("regex", True)
            for b in bars1
        )
        return has_auth

def check_tree_flags_only_barred() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        root = td / "tree"
        root.mkdir()
        (root / "main.py").write_text("def main(): pass\n", encoding="utf-8")
        bad_content = "Uses " + _eu() + '"~/' + 'workspace' + '/...") call.\n'
        (root / "notes.md").write_text(bad_content, encoding="utf-8")
        barf = td / "bars.json"
        _run(["extract", "--out", str(barf)])
        result = _run(["check-tree", "--dir", str(root), "--bars", str(barf)])
        out = result.stdout + result.stderr
        success = (
            result.returncode != 0
            and "REJECT" in out
            and "notes.md" in out
            and "main.py" not in out
            and "generic:expanduser" in out
        )
        return success

_DECLARED = "toolshop/toolshop-backlog/toolshop_backlog.py"
_UNDECLARED = "toolshop/promotion-pipeline/pipeline.py"

def _packet_text() -> str:
    return ("# Packet\n\n## EDITED MODULES\nThis packet edits the "
            "module(s) below.\n- " + _DECLARED + "\n\n## TASK\nFix it.\n")

def _return_text(*paths: str) -> str:
    out = []
    for p in paths:
        out.append("===== FILE: " + p + " =====")
        out.append("content = 1\n")
        out.append("===== END FILE =====")
    return "\n".join(out) + "\n"

def _scope_run(td: Path, packet: str, ret: str, manifest: str = "") -> subprocess.CompletedProcess:
    pf = td / "packet.md"
    pf.write_text(packet, encoding="utf-8")
    rf = td / "return.txt"
    rf.write_text(ret, encoding="utf-8")
    args = ["check-scope", "--packet", str(pf), "--return", str(rf)]
    if manifest:
        mf = td / "manifest.json"
        mf.write_text(manifest, encoding="utf-8")
        args += ["--manifest", str(mf)]
    return _run(args)

def scope_declared_module_passes() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        ret = _return_text("toolshop_backlog.py", "battery.py", "manifest.json")
        res = _scope_run(td, _packet_text(), ret)
        out = res.stdout + res.stderr
        if res.returncode != 0 or "VERDICT PASS" not in out or "REJECT" in out:
            return False
        # integration: the standard check path enforces scope with --packet
        barf = td / "bars.json"
        _run(["extract", "--out", str(barf)])
        pf = td / "packet.md"
        rf = td / "return.txt"
        res2 = _run(["check", "--return", str(rf), "--bars", str(barf),
                     "--packet", str(pf)])
        out2 = res2.stdout + res2.stderr
        return res2.returncode == 0 and "VERDICT PASS" in out2

def scope_undeclared_module_refused_named() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        ret = _return_text(_UNDECLARED)
        res = _scope_run(td, _packet_text(), ret)
        out = res.stdout + res.stderr
        return (res.returncode == 1 and "VERDICT REJECT" in out
                and "BAR-S13-RETURN-SIDE" in out and "pipeline.py" in out)

def scope_mixed_refused_names_undeclared() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        ret = _return_text("toolshop_backlog.py", _UNDECLARED, "battery.py")
        res = _scope_run(td, _packet_text(), ret)
        out = res.stdout + res.stderr
        return (res.returncode == 1 and "VERDICT REJECT" in out
                and ("module=" + _UNDECLARED) in out
                and ("module=" + _DECLARED) not in out)

def scope_no_declaration_unaffected() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        ret = _return_text(_UNDECLARED)
        res = _scope_run(td, "# Packet\n\n## TASK\nNew tool.\n", ret)
        out = res.stdout + res.stderr
        return res.returncode == 0 and "VERDICT PASS" in out and "REJECT" not in out

def scope_manifest_declaration_honoured() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        manifest = json.dumps({"edited_modules": [_DECLARED]})
        bad = _scope_run(td, "# Packet\n", _return_text(_UNDECLARED), manifest)
        out_bad = bad.stdout + bad.stderr
        if bad.returncode != 1 or "BAR-S13-RETURN-SIDE" not in out_bad:
            return False
        good = _scope_run(td, "# Packet\n", _return_text("toolshop_backlog.py"), manifest)
        out_good = good.stdout + good.stderr
        return good.returncode == 0 and "VERDICT PASS" in out_good

def gate_error_named_not_traceback() -> bool:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        barf = td / "bars.json"
        barf.write_text("not json at all", encoding="utf-8")
        rf = td / "return.txt"
        rf.write_text("clean text\n", encoding="utf-8")
        res = _run(["check", "--return", str(rf), "--bars", str(barf)])
        return (res.returncode == 2 and "GATE-ERROR" in res.stderr
                and "Traceback" not in res.stderr and "VERDICT" not in res.stdout)

def run_battery() -> int:
    tests = [
        ("barred_defect_rejected_named", barred_defect_rejected_named),
        ("clean_return_passes", clean_return_passes),
        ("generic_patterns_rejected", generic_patterns_rejected),
        ("author_seat_line_exempt", author_seat_line_exempt),
        ("extraction_deterministic_and_authored", extraction_deterministic_and_authored),
        ("check_tree_flags_only_barred", check_tree_flags_only_barred),
        ("scope_declared_module_passes", scope_declared_module_passes),
        ("scope_undeclared_module_refused_named", scope_undeclared_module_refused_named),
        ("scope_mixed_refused_names_undeclared", scope_mixed_refused_names_undeclared),
        ("scope_no_declaration_unaffected", scope_no_declaration_unaffected),
        ("scope_manifest_declaration_honoured", scope_manifest_declaration_honoured),
        ("gate_error_named_not_traceback", gate_error_named_not_traceback),
    ]
    all_passed = True
    for name, func in tests:
        try:
            if func():
                print(f"CASE {name} PASS must")
            else:
                print(f"CASE {name} FAIL must")
                all_passed = False
        except Exception:
            print(f"CASE {name} FAIL must")
            all_passed = False
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(run_battery())
