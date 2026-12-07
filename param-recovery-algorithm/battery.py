#!/usr/bin/env python3
"""Battery for param-recovery-algorithm (tsb-paramr3).

Deletes prior outputs, runs the real tool (python3 main.py, cwd = tool tree),
parses the report, and derives EVERY verdict from actual report content and
artifact presence. All paths anchored to Path(__file__).parent. No source
reading of main.py, no unconditional PASS, no stub assertions.
"""
import subprocess
import sys
import json
from pathlib import Path


EXPECTED_SLOTS = [
    "IDX:00000088", "IDX:00000089", "IDX:0000008A", "IDX:0000008B",
    "IDX:0000008C", "IDX:0000008D", "IDX:0000008E", "IDX:0000008F",
    "IDX:00000090", "IDX:00000091", "IDX:00000092", "IDX:00000093",
    "IDX:00000094", "IDX:00000095", "IDX:00000096", "IDX:00000097",
    "IDX:00000098", "IDX:00000099", "IDX:0000009A", "IDX:0000009B",
    "IDX:0000009C", "IDX:0000009D", "IDX:0000009E", "IDX:000000AF",
    "IDX:000000B0", "IDX:000000B1", "IDX:000000B2", "IDX:000000B3",
    "IDX:000000B4", "IDX:000000B5", "IDX:000000B6", "IDX:000000B7",
    "IDX:000000B8", "IDX:000000B9", "IDX:000000BB", "IDX:000000BC",
    "IDX:000000BD", "IDX:000000BE", "IDX:000000BF", "IDX:000000C0",
    "IDX:000000C1", "IDX:000000C2", "IDX:000000C3", "IDX:000000C5"
]


def main():
    tool_dir = Path(__file__).resolve().parent
    workspace = tool_dir / "workspace"
    report_path = workspace / "param-recovery-report.json"
    compiled_path = workspace / "param-index-compiled.acl"
    journal_path = workspace / "registration-journal.log"

    for path in (report_path, compiled_path, journal_path):
        if path.exists():
            path.unlink()

    proc = subprocess.run(
        ["python3", "main.py"],
        cwd=tool_dir,
        capture_output=True,
        text=True,
        timeout=30
    )
    rc = proc.returncode

    report = None
    try:
        if report_path.exists():
            report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        report = None

    all_pass = True

    # CASE classification
    ct = report.get("classification_table") if report else None
    if (isinstance(ct, dict) and len(ct) == 44 and
            set(ct.keys()) == set(EXPECTED_SLOTS)):
        print("CASE classification PASS must")
    else:
        print("CASE classification FAIL must")
        all_pass = False

    # CASE reconstruction
    recon = report.get("reconstructed_rows") if report else None
    has_common = False
    has_one_off = False
    if isinstance(recon, list) and len(recon) > 0:
        for row in recon:
            if isinstance(row, dict):
                if row.get("class") == "COMMON":
                    has_common = True
                if row.get("class") == "ONE-OFF":
                    has_one_off = True
    if has_common and has_one_off:
        print("CASE reconstruction PASS must")
    else:
        print("CASE reconstruction FAIL must")
        all_pass = False

    # CASE proof_by_load
    proofs = report.get("proofs") if report else None
    proofs_ok = False
    if isinstance(proofs, list) and len(proofs) > 0:
        all_pass_status = all(
            isinstance(p, dict) and p.get("proof_status") == "PASS"
            for p in proofs
        )
        has_common_proof = any(
            p.get("owner") == "work-dispatcher" for p in proofs if isinstance(p, dict)
        )
        has_oneoff_proof = any(
            p.get("owner") in ("journalist-view-renderer", "score-view-maintainer",
                               "canary-tool", "pbip-converter-tool")
            for p in proofs if isinstance(p, dict)
        )
        if all_pass_status and has_common_proof and has_oneoff_proof:
            proofs_ok = True
    if proofs_ok:
        print("CASE proof_by_load PASS must")
    else:
        print("CASE proof_by_load FAIL must")
        all_pass = False

    # CASE compiled_artifact
    compiled_ok = False
    cidx = report.get("compiled_index") if report else None
    if (isinstance(cidx, dict) and len(cidx) > 0 and compiled_path.exists()):
        try:
            json.loads(compiled_path.read_text(encoding="utf-8"))
            compiled_ok = True
        except Exception:
            pass
    if compiled_ok:
        print("CASE compiled_artifact PASS must")
    else:
        print("CASE compiled_artifact FAIL must")
        all_pass = False

    # CASE journal_append
    journal_ok = False
    if journal_path.exists() and journal_path.stat().st_size > 0:
        try:
            lines = [line.strip() for line in journal_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            if lines:
                for line in lines:
                    json.loads(line)
                journal_ok = True
        except Exception:
            pass
    if journal_ok:
        print("CASE journal_append PASS must")
    else:
        print("CASE journal_append FAIL must")
        all_pass = False

    # CASE unrecoverable_reported
    unrec = report.get("unrecoverable") if report else None
    if isinstance(unrec, list) and "IDX:00000088" in [str(x).strip() for x in unrec]:
        print("CASE unrecoverable_reported PASS must")
    else:
        print("CASE unrecoverable_reported FAIL must")
        all_pass = False

    # CASE outputs_written
    outputs_ok = False
    if report_path.exists():
        try:
            json.loads(report_path.read_text(encoding="utf-8"))
            outputs_ok = True
        except Exception:
            pass
    if outputs_ok:
        print("CASE outputs_written PASS must")
    else:
        print("CASE outputs_written FAIL must")
        all_pass = False

    if rc != 0:
        all_pass = False
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
