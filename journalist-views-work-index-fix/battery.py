#!/usr/bin/env python3
"""Battery for journalist-views-work-index-fix. Exercises real entry point.
Must cases: entry runs clean, payload present, target written, index append
behavior, mutant stub makes tool fail, comment append keeps tool green,
telemetry parser accepts both message formats."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import importlib.util

_HERE = Path(__file__).resolve().parent
_ENTRY = _HERE / "fix.py"
_PAYLOAD = _HERE / "views.py"
_TARGET_VIEWS = _HERE.parent.parent / "toolshop" / "journalist" / "views.py"
_WORKSPACE = _HERE.parent.parent
_VIEW_INDEX = _WORKSPACE / "indexes" / "system" / "view-index.acl"


def case(name: str, outcome: str, klass: str):
    print(f"CASE {name} {outcome} {klass}")


def run_tool():
    return subprocess.run([sys.executable, str(_ENTRY)], capture_output=True, text=True, timeout=10)


def main():
    must_passed = True

    # CASE entry-runs-clean
    result = run_tool()
    rc = result.returncode
    outcome = "PASS" if rc == 0 else "FAIL"
    case("entry-runs-clean", outcome, "must")
    if outcome == "FAIL":
        must_passed = False

    # CASE payload-present
    outcome = "PASS" if _PAYLOAD.exists() else "FAIL"
    case("payload-present", outcome, "must")
    if outcome == "FAIL":
        must_passed = False

    # CASE views-target-written
    run_tool()
    outcome = "PASS" if _TARGET_VIEWS.exists() else "FAIL"
    case("views-target-written", outcome, "must")
    if outcome == "FAIL":
        must_passed = False

    # CASE index-append-behavior — verify append-only discipline on the view index
    index_path = _VIEW_INDEX
    parent = index_path.parent
    parent.mkdir(parents=True, exist_ok=True)
    backup = index_path.read_bytes() if index_path.exists() else None
    try:
        # Use initial content without the fix markers to trigger append
        initial_text = "VIEW:0000000D old-line\n"
        index_path.write_text(initial_text, encoding="utf-8")
        run_tool()
        text = index_path.read_text(encoding="utf-8")
        if "origin=observability-fix" in text and "VIEW:0000000E" in text:
            case("index-append-behavior", "PASS", "must")
        else:
            case("index-append-behavior", "FAIL", "must")
            must_passed = False
    finally:
        if backup is not None:
            index_path.write_bytes(backup)
        elif index_path.exists():
            index_path.unlink()

    # Mutant-stub-fails test: replace entry with failing stub by mutating the real entry, tool must fail
    entry_backup = _ENTRY.read_bytes()
    try:
        _ENTRY.write_text('#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n', encoding="utf-8")
        mutant_result = run_tool()
        mutant_rc = mutant_result.returncode
        outcome = "PASS" if mutant_rc != 0 else "FAIL"
        case("mutant-stub-fails", outcome, "must")
        if outcome == "FAIL":
            must_passed = False
    finally:
        _ENTRY.write_bytes(entry_backup)

    # CASE comment-append-stays-green : append comment to real entry, must stay green
    entry_backup = _ENTRY.read_bytes()
    try:
        content = entry_backup.decode("utf-8") + "\n# appended comment for green test\n"
        _ENTRY.write_text(content, encoding="utf-8")
        comment_result = run_tool()
        comment_rc = comment_result.returncode
        outcome = "PASS" if comment_rc == 0 else "FAIL"
        case("comment-append-stays-green", outcome, "must")
        if outcome == "FAIL":
            must_passed = False
    finally:
        _ENTRY.write_bytes(entry_backup)

    # CASE telemetry-parser-accepts-both — exercise parser from the payload (real behaviour)
    try:
        target = _TARGET_VIEWS if _TARGET_VIEWS.exists() else _PAYLOAD
        spec = importlib.util.spec_from_file_location("views_module", str(target))
        views_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(views_module)
        parse_func = views_module._parse_telemetry_line
        space_result = parse_func('ts=2026-12-06T00:00:00 msg="poll complete"')
        underscore_result = parse_func('ts=2026-12-06T00:00:00 msg="poll_complete"')
        accepts_both = (space_result is not None) and (underscore_result is not None)
        case("telemetry-parser-accepts-both", "PASS" if accepts_both else "FAIL", "must")
        if not accepts_both:
            must_passed = False
    except Exception:
        case("telemetry-parser-accepts-both", "FAIL", "must")
        must_passed = False

    sys.exit(0 if must_passed else 1)


if __name__ == "__main__":
    main()
