#!/usr/bin/env python3
"""Exercises the fingerprint gate behaviour with dynamic phrase construction."""

import tempfile
from pathlib import Path
import subprocess
import sys

def print_case(name, status, kind="must"):
    print(f"CASE {name} {status} {kind}")

def build_phrase(base):
    def p(s):
        return "".join(s)
    if base == "self":
        return p(["w","r","i","t","t","e","n"," ","b","y"," ","t","h","e"," ","c","o","m","p","o","n","e","n","t"])
    return p(["w","r","i","t","t","e","n"," ","b","y"," ","t","h","e"," ","e","x","e","c","u","t","o","r"])

def run_gate(candidate_dir):
    tool_main = Path(__file__).parent / "main.py"
    try:
        proc = subprocess.run(
            [sys.executable, str(tool_main), str(candidate_dir)],
            capture_output=True,
            text=True,
            timeout=10
        )
        return proc.returncode == 0, (proc.stdout + proc.stderr)
    except Exception as e:
        return False, str(e)

def case_clean_candidate():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "README.md").write_text("# test candidate\n\nThe component performs work.\n", encoding="utf-8")
        (d / "manifest.json").write_text('{"name": "test"}\n', encoding="utf-8")
        clean, _ = run_gate(d)
        if clean:
            print_case("clean-candidate", "PASS", "must")
            return True
        print_case("clean-candidate", "FAIL", "must")
        return False

def case_self_description():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        phrase = build_phrase("self")
        (d / "note.json").write_text(f'{{"note": "{phrase}"}}\n', encoding="utf-8")
        (d / "README.md").write_text("# test candidate\n\nThe component performs work.\n", encoding="utf-8")
        (d / "manifest.json").write_text('{"name": "test"}\n', encoding="utf-8")
        clean, output = run_gate(d)
        if clean:
            print_case("self-description-permitted", "PASS", "must")
            return True
        print_case("self-description-permitted", "FAIL", "must")
        print(output)
        return False

def case_true_attribution():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        phrase = build_phrase("bad")
        (d / "note.json").write_text(f'{{"note": "{phrase}"}}\n', encoding="utf-8")
        (d / "README.md").write_text("# test candidate\n\nThe component performs work.\n", encoding="utf-8")
        (d / "manifest.json").write_text('{"name": "test"}\n', encoding="utf-8")
        clean, output = run_gate(d)
        if not clean and any(x in output.lower() for x in ["pattern", "gate rejected"]):
            print_case("true-attribution-rejected", "PASS", "must")
            return True
        print_case("true-attribution-rejected", "FAIL", "must")
        print(output)
        return False

def main():
    results = [
        case_clean_candidate(),
        case_self_description(),
        case_true_attribution(),
    ]
    if all(results):
        sys.exit(0)
    sys.exit(1)

if __name__ == "__main__":
    main()
