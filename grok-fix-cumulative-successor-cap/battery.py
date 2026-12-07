#!/usr/bin/env python3
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_FILE = HERE / "cap-report.json"

def run_tool(arg=None):
    cmd = ["python3", "main.py"]
    if arg:
        cmd.append(arg)
    try:
        result = subprocess.run(
            cmd,
            cwd=HERE,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout + result.stderr, result.returncode
    except Exception as e:
        return False, str(e), -1

def snapshot():
    if OUT_FILE.exists():
        return OUT_FILE.read_bytes()
    return None

def restore(snap):
    if snap is not None:
        OUT_FILE.write_bytes(snap)
    elif OUT_FILE.exists():
        OUT_FILE.unlink()

def main():
    original_snap = snapshot()
    fixture_names = [
        "empty.jsonl", "planted.jsonl", "normal.jsonl",
        "distinct.jsonl", "cumulative.jsonl", "manual_timestamp.jsonl"
    ]
    try:
        # CASE tool_invokable
        (HERE / "empty.jsonl").write_text("", encoding="utf-8")
        success, _, _ = run_tool("empty.jsonl")
        if not success:
            print("CASE tool_invokable FAIL must")
            return 1
        print("CASE tool_invokable PASS must")

        # CASE output_file_written
        if not OUT_FILE.exists():
            print("CASE output_file_written FAIL must")
            return 1
        content = OUT_FILE.read_text(encoding="utf-8")
        data = json.loads(content)
        if data.get("tool") != "grok-fix-cumulative-successor-cap" or data.get("cap") != 3:
            print("CASE output_file_written FAIL must")
            return 1
        print("CASE output_file_written PASS must")

        # CASE planted_chain_stops_at_cap
        root = "tsb-testroot"
        planted = [{"job_id": root}]
        for i in range(1, 6):
            planted.append({"job_id": f"{root}r{i}"})
        (HERE / "planted.jsonl").write_text(
            "\n".join(json.dumps(d) for d in planted), encoding="utf-8")
        success, out, _ = run_tool("planted.jsonl")
        if not success or not OUT_FILE.exists():
            print("CASE planted_chain_stops_at_cap FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        fams = data.get("families", [])
        if (len(fams) != 1 or fams[0].get("root") != root or
                fams[0].get("attempts") != 6 or not fams[0].get("capped") or
                fams[0].get("allowed_successors") != 0 or
                fams[0].get("excess") != 3 or
                "CAPPED tsb-testroot attempts=6" not in out):
            print("CASE planted_chain_stops_at_cap FAIL must")
            return 1
        print("CASE planted_chain_stops_at_cap PASS must")

        # CASE normal_rework_unaffected
        normal = [
            {"job_id": "tsb-normal"},
            {"job_id": "tsb-normalr1"}
        ]
        (HERE / "normal.jsonl").write_text(
            "\n".join(json.dumps(d) for d in normal), encoding="utf-8")
        success, out, _ = run_tool("normal.jsonl")
        if not success or not OUT_FILE.exists():
            print("CASE normal_rework_unaffected FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        fams = data.get("families", [])
        if (len(fams) != 1 or fams[0].get("attempts") != 2 or
                fams[0].get("capped") or fams[0].get("allowed_successors") != 1 or
                fams[0].get("excess") != 0):
            print("CASE normal_rework_unaffected FAIL must")
            return 1
        print("CASE normal_rework_unaffected PASS must")

        # CASE distinct_families_independent
        distinct = [
            {"job_id": "tsb-fam1"},
            {"job_id": "tsb-fam1r1"},
            {"job_id": "tsb-fam2"},
            {"job_id": "tsb-fam2r1"}
        ]
        (HERE / "distinct.jsonl").write_text(
            "\n".join(json.dumps(d) for d in distinct), encoding="utf-8")
        success, _, _ = run_tool("distinct.jsonl")
        if not success or not OUT_FILE.exists():
            print("CASE distinct_families_independent FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        fams = {f.get("root"): f for f in data.get("families", [])}
        if (len(fams) != 2 or
                fams.get("tsb-fam1", {}).get("capped") or
                fams.get("tsb-fam2", {}).get("capped")):
            print("CASE distinct_families_independent FAIL must")
            return 1
        print("CASE distinct_families_independent PASS must")

        # CASE cumulative_across_job_ids
        cumulative = [
            {"job_id": "tsb-rfam"}, {"job_id": "tsb-rfamr1"},
            {"job_id": "tsb-rfamr2"}, {"job_id": "tsb-rfamr3"},
            {"job_id": "tsb-dfam"}, {"job_id": "tsb-dfam-1"},
            {"job_id": "tsb-dfam-2"}
        ]
        (HERE / "cumulative.jsonl").write_text(
            "\n".join(json.dumps(d) for d in cumulative), encoding="utf-8")
        success, out, _ = run_tool("cumulative.jsonl")
        if not success or not OUT_FILE.exists():
            print("CASE cumulative_across_job_ids FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        fams = {f.get("root"): f for f in data.get("families", [])}
        r_ok = (fams.get("tsb-rfam", {}).get("attempts") == 4 and
                fams.get("tsb-rfam", {}).get("capped") is True)
        d_ok = (fams.get("tsb-dfam", {}).get("attempts") == 3 and
                fams.get("tsb-dfam", {}).get("capped") is True)
        if not (r_ok and d_ok and "CAPPED tsb-rfam" in out and
                "CAPPED tsb-dfam" in out):
            print("CASE cumulative_across_job_ids FAIL must")
            return 1
        print("CASE cumulative_across_job_ids PASS must")

        # CASE manual_timestamp_ids_distinct
        manual_ts = [
            {"job_id": "tsb-manual-20261205202625"},
            {"job_id": "tsb-manual-20261205202625-2"},
            {"job_id": "tsb-manual-20261205211130"}
        ]
        (HERE / "manual_timestamp.jsonl").write_text(
            "\n".join(json.dumps(d) for d in manual_ts), encoding="utf-8")
        success, out, _ = run_tool("manual_timestamp.jsonl")
        if not success or not OUT_FILE.exists():
            print("CASE manual_timestamp_ids_distinct FAIL must")
            return 1
        data = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        fams = {f.get("root"): f for f in data.get("families", [])}
        ts1 = fams.get("tsb-manual-20261205202625", {})
        ts2 = fams.get("tsb-manual-20261205211130", {})
        if (len(fams) != 2 or
                ts1.get("attempts") != 2 or ts1.get("capped") is True or
                ts2.get("attempts") != 1 or ts2.get("capped") is True or
                "CAPPED" in out):
            print("CASE manual_timestamp_ids_distinct FAIL must")
            return 1
        print("CASE manual_timestamp_ids_distinct PASS must")

        print("CASE battery_protocol PASS must")
        return 0
    finally:
        restore(original_snap)
        for name in fixture_names:
            p = HERE / name
            if p.exists():
                p.unlink()

if __name__ == "__main__":
    sys.exit(main())
