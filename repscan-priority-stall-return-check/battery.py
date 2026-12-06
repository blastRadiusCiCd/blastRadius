#!/usr/bin/env python3
"""Battery for repscan-priority-stall-return-check.

Follows the promotion pipeline battery protocol: one CASE line per test,
exactly "CASE <name> PASS|FAIL must|opt". Exits 0 only if every must
case passes. Exercises real tool behaviour via subprocess (fails if
entry is stubbed)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_tool(expected_content, pen_files, out_path=None):
    with tempfile.TemporaryDirectory() as tmpd:
        tmp = Path(tmpd)
        expected_file = tmp / "expected.txt"
        if isinstance(expected_content, (list, tuple)):
            expected_file.write_text("\n".join(expected_content), encoding="utf-8")
        else:
            expected_file.write_text(str(expected_content), encoding="utf-8")

        pen_dir = tmp / "pen-output"
        pen_dir.mkdir()
        for name in pen_files:
            (pen_dir / name).touch()

        cmd = [
            "python3",
            "repscan-priority-stall-return-check.py",
            "--expected", str(expected_file),
            "--pen-dir", str(pen_dir)
        ]
        if out_path:
            cmd.extend(["--out", str(out_path)])

        proc = subprocess.run(
            cmd,
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=10
        )

        output = proc.stdout.strip()
        lines = output.splitlines()
        human_line = lines[0] if lines else ""
        json_text = "\n".join(lines[1:]) if len(lines) > 1 else "{}"
        try:
            report = json.loads(json_text)
        except Exception:
            report = {"parse_error": True}

        return {
            "returncode": proc.returncode,
            "human_line": human_line,
            "report": report,
            "stderr": proc.stderr.strip()
        }


def case_all_returned():
    r = run_tool(
        ["ARCH-001", "ARCH-002"],
        ["ARCH-001-RESULT.json", "ARCH-002-RETURN.json"]
    )
    if (r["returncode"] == 0 and
            r["report"].get("stall") is False and
            len(r["report"].get("missing", [])) == 0 and
            "NO STALL" in r["human_line"]):
        print("CASE all-returned PASS must")
        return True
    print("CASE all-returned FAIL must")
    return False


def case_single_missing():
    r = run_tool(
        ["ARCH-001", "ARCH-002", "ARCH-003"],
        ["ARCH-001-RESULT.json", "ARCH-003-RESULT.json"]
    )
    if (r["returncode"] == 1 and
            r["report"].get("stall") is True and
            r["report"].get("missing") == ["ARCH-002"] and
            "PRIORITY STALL: ARCH-002" in r["human_line"]):
        print("CASE single-missing PASS must")
        return True
    print("CASE single-missing FAIL must")
    return False


def case_return_artifact():
    r = run_tool(
        ["ARCH-004"],
        ["ARCH-004-RETURN.data"]
    )
    if (r["returncode"] == 0 and
            r["report"].get("stall") is False and
            "ARCH-004" in r["report"].get("returned", [])):
        print("CASE return-artifact PASS must")
        return True
    print("CASE return-artifact FAIL must")
    return False


def case_prefix_trap():
    r = run_tool(
        ["ARCH-00007"],
        ["ARCH-000070-RESULT.json"]
    )
    if (r["returncode"] == 1 and
            r["report"].get("missing") == ["ARCH-00007"] and
            "PRIORITY STALL" in r["human_line"]):
        print("CASE prefix-trap PASS must")
        return True
    print("CASE prefix-trap FAIL must")
    return False


def case_duplicates():
    content = "ARCH-005\n# comment\nARCH-005\n\nARCH-006"
    r = run_tool(
        content,
        ["ARCH-005-RESULT.json", "ARCH-006-RESULT.json"]
    )
    if (r["returncode"] == 0 and
            r["report"].get("checked") == 2 and
            sorted(r["report"].get("returned", [])) == ["ARCH-005", "ARCH-006"]):
        print("CASE duplicates-ignored PASS must")
        return True
    print("CASE duplicates-ignored FAIL must")
    return False


def main():
    must_cases = [
        case_all_returned,
        case_single_missing,
        case_return_artifact,
        case_prefix_trap,
        case_duplicates
    ]
    passed = sum(1 for case in must_cases if case())
    total_must = len(must_cases)
    print(f"{passed}/{total_must} must cases passed")
    sys.exit(0 if passed == total_must else 1)


if __name__ == "__main__":
    main()
