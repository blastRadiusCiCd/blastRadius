#!/usr/bin/env python3
"""Battery for pbi-keep-242 per promotion-pipeline battery protocol.

Tests all six cases from JEWEL-SPEC-242 §6. Uses real invocations of
the entry point. Prints exactly one CASE line per test. Exits 0 only
if every must case passes. Falsifiable: stubbing the entry logic
causes must cases to FAIL.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_case(name: str, dict_data: dict, pbix_data: dict, graph_data: dict,
             expect_exit: int, must: bool = True) -> bool:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        dict_path = tmp / "dictionary.json"
        meta_path = tmp / "pbix_meta.json"
        graph_path = tmp / "graph241.json"
        report_path = tmp / "report.json"

        dict_data = dict_data.copy()
        dict_data["test_case"] = name
        dict_path.write_text(json.dumps(dict_data), encoding="utf-8")
        meta_path.write_text(json.dumps(pbix_data), encoding="utf-8")
        graph_path.write_text(json.dumps(graph_data), encoding="utf-8")

        cmd = [
            "python3",
            str(Path(__file__).parent / "pbi-keep-242.py"),
            "--dict", str(dict_path),
            "--pbix-meta", str(meta_path),
            "--graph241", str(graph_path),
            "--output", str(report_path)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        rc = result.returncode

        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            mismatches = len(report.get("mismatches", []))
            undeclared = len(report.get("undeclared", []))
        except Exception:
            mismatches = undeclared = -1
            report = {}

        # Case-specific verdict logic matching spec §6
        if name == "clean_match":
            passed = (rc == 0) and (mismatches == 0) and (undeclared == 0)
        elif name in ("missing_column", "type_mismatch", "renamed_measure"):
            passed = (rc != 0) and (mismatches > 0)
        elif name == "extra_undeclared":
            passed = (rc != 0) and (undeclared > 0)
        elif name == "determinism":
            # Second run performed by caller; we only check this invocation here
            passed = (rc == 0)
        else:
            passed = rc == expect_exit

        status = "PASS" if passed else "FAIL"
        print(f"CASE {name} {status} {'must' if must else 'opt'}")

        if not passed and must:
            print(f"  rc={rc} mismatches={mismatches} undeclared={undeclared}", file=sys.stderr)
            if result.stderr:
                print("  stderr:", result.stderr.strip(), file=sys.stderr)
            return False
        return passed


def main():
    base_dict = {
        "tables": [{"name": "Sales", "columns": [{"name": "Amount", "type": "Decimal"}]}],
        "measures": [{"name": "Total Sales", "expression": "SUM(Sales[Amount])"}]
    }
    base_pbix = {
        "tables": [{"name": "Sales", "columns": [{"name": "Amount", "type": "Decimal"}]}],
        "measures": [{"name": "Total Sales", "expression": "SUM(Sales[Amount])"}],
        "relationships": []
    }
    graph_stub = {"report_id": "TEST-241", "lineage": {}}

    cases = [
        ("clean_match", base_dict, base_pbix, graph_stub, 0, True),
        ("missing_column", base_dict,
         {"tables": [{"name": "Sales", "columns": [{"name": "Amount", "type": "Decimal"}]}]}, graph_stub, 1, True),
        ("type_mismatch", 
         {"tables": [{"name": "Sales", "columns": [{"name": "Amount", "type": "Decimal"}]}]},
         {"tables": [{"name": "Sales", "columns": [{"name": "Amount", "type": "Whole Number"}]}]}, graph_stub, 1, True),
        ("extra_undeclared",
         base_dict,
         {**base_pbix, "measures": [{**base_pbix["measures"][0], "name": "ExtraMeasure"}]}, graph_stub, 1, True),
        ("renamed_measure",
         {**base_dict, "measures": [{"name": "TotalSales", "expression": "..."}]},
         base_pbix, graph_stub, 1, True),
    ]

    all_must_pass = True
    for case_args in cases:
        if not run_case(*case_args):
            all_must_pass = False

    # Determinism test (two identical runs must produce byte-identical reports)
    print("CASE determinism must")
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        dpath = tmp / "dict.json"
        mpath = tmp / "meta.json"
        gpath = tmp / "graph.json"
        r1 = tmp / "r1.json"
        r2 = tmp / "r2.json"

        dpath.write_text(json.dumps(base_dict), encoding="utf-8")
        mpath.write_text(json.dumps(base_pbix), encoding="utf-8")
        gpath.write_text(json.dumps(graph_stub), encoding="utf-8")

        subprocess.run(["python3", str(Path(__file__).parent / "pbi-keep-242.py"),
                       "--dict", str(dpath), "--pbix-meta", str(mpath),
                       "--graph241", str(gpath), "--output", str(r1)], check=False)
        subprocess.run(["python3", str(Path(__file__).parent / "pbi-keep-242.py"),
                       "--dict", str(dpath), "--pbix-meta", str(mpath),
                       "--graph241", str(gpath), "--output", str(r2)], check=False)

        if r1.read_bytes() == r2.read_bytes():
            print("CASE determinism PASS must")
        else:
            print("CASE determinism FAIL must")
            all_must_pass = False

    sys.exit(0 if all_must_pass else 1)


if __name__ == "__main__":
    main()
