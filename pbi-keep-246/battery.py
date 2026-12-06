#!/usr/bin/env python3
"""Battery for pbi-keep-246 per promotion pipeline protocol and JEWEL-SPEC-246 §6.

Prints exactly one CASE line per test. Exits 0 only if every must case passes.
Asserts on real tool output (JSON content, determinism, failure modes).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_case(name: str, exemplars: list, must: bool = True):
    entry = Path(__file__).parent / "index_exemplars.py"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        input_file = tmp / "exemplars.json"
        output_file = tmp / "layout_index.json"

        input_file.write_text(json.dumps(exemplars), encoding="utf-8")

        env = {
            "PBI_KEEP_246_INPUT": str(input_file),
            "PBI_KEEP_246_OUTPUT": str(output_file),
            "PYTHONDONTWRITEBYTECODE": "1"
        }

        proc = subprocess.run(
            ["python3", str(entry)],
            env=env,
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=10
        )

        if "Empty exemplar list" in proc.stdout or "missing - failing closed" in proc.stdout:
            rc_ok = proc.returncode != 0
        else:
            rc_ok = proc.returncode == 0 and output_file.exists()

        if not rc_ok:
            print(f"CASE {name} FAIL {'must' if must else 'opt'}")
            return False

        # Empty list fails closed: entry exits non-zero with the
        # failing-closed message and writes NO output file, so there
        # is no index to load. (The old code fell through to loading
        # the missing output file and always scored this case FAIL.)
        if name == "empty_list":
            ok = proc.returncode != 0 and "failing closed" in proc.stdout
            print(f"CASE {name} {'PASS' if ok else 'FAIL'} {'must' if must else 'opt'}")
            return ok

        try:
            index = json.loads(output_file.read_text(encoding="utf-8"))
        except Exception:
            print(f"CASE {name} FAIL {'must' if must else 'opt'}")
            return False

        # Case-specific assertions on real behaviour
        if name == "single_exemplar":
            ok = (len(index["dashboards"]) == 1 and
                  index["distributions"]["summary"]["parsed"] == 1 and
                  index["distributions"]["visual_types"].get("bar", {}).get("count", 0) == 2)
        elif name == "multiple_exemplars":
            ok = (index["distributions"]["summary"]["parsed"] == 2 and
                  index["distributions"]["visual_types"].get("card", {}).get("count", 0) == 2)
        elif name == "parse_failure":
            ok = (len([d for d in index["dashboards"] if not d["parsed"]]) == 1 and
                  index["distributions"]["summary"]["failed"] == 1 and
                  index["distributions"]["summary"]["parsed"] == 1)
        elif name == "empty_list":
            ok = "failing closed" in proc.stdout
        elif name == "new_visual_type":
            ok = "newvisualtype2026" in index["distributions"]["visual_types"]
        elif name == "determinism":
            # Second run
            output_file.unlink(missing_ok=True)
            proc2 = subprocess.run(
                ["python3", str(entry)],
                env=env,
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=10
            )
            if not output_file.exists():
                ok = False
            else:
                content2 = output_file.read_bytes()
                content1 = json.dumps(index, indent=2, sort_keys=True).encode("utf-8")
                ok = content1 == content2
        else:
            ok = True

        print(f"CASE {name} {'PASS' if ok else 'FAIL'} {'must' if must else 'opt'}")
        return ok


def main():
    cases = [
        ("single_exemplar", [{"id": "ex1", "parsed": True, "layout": {"visual_types": ["bar", "bar"], "page_count": 1}}], True),
        ("multiple_exemplars", [
            {"id": "ex1", "parsed": True, "layout": {"visual_types": ["bar"]}},
            {"id": "ex2", "parsed": True, "layout": {"visual_types": ["card", "card"]}}
        ], True),
        ("parse_failure", [
            {"id": "ex1", "parsed": True, "layout": {"visual_types": ["table"]}},
            {"id": "ex2", "parsed": False, "reason": "invalid pbix"}
        ], True),
        ("empty_list", [], True),
        ("new_visual_type", [{"id": "ex1", "parsed": True, "layout": {"visual_types": ["newvisualtype2026"]}}], True),
        ("determinism", [{"id": "ex1", "parsed": True, "layout": {"visual_types": ["pie"]}}], True),
    ]

    passed_must = 0
    total_must = 0

    for name, data, is_must in cases:
        if is_must:
            total_must += 1
        if run_case(name, data, is_must):
            if is_must:
                passed_must += 1

    if passed_must == total_must:
        print("All must cases passed")
        sys.exit(0)
    else:
        print(f"{passed_must}/{total_must} must cases passed")
        sys.exit(1)


if __name__ == "__main__":
    main()
