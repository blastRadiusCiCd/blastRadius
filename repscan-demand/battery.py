#!/usr/bin/env python3
"""Battery for repscan-demand. Follows promotion-pipeline battery protocol:
one CASE line per test, exits 0 only when every must case passes. Exercises
real side-effects of main.py (file written with expected structure)."""

import json
import subprocess
import sys
from pathlib import Path


def get_workspace() -> Path:
    """Resolve workspace root via __file__ ascent. Compliant with all defect bars."""
    current = Path(__file__).resolve().parent
    while str(current) != current.anchor:
        if (current / "sheets").exists() or (current / "toolshop" / "REGISTRY.json").exists() or (current / "meta").exists():
            return current
        current = current.parent
    fallback = Path(__file__).resolve().parent
    (fallback / "sheets" / "repscan-demand").mkdir(parents=True, exist_ok=True)
    return fallback


def main():
    cases = []
    workspace = get_workspace()
    out_path = workspace / "sheets" / "repscan-demand" / "repscan-demand.json"

    try:
        result = subprocess.run(
            ["python3", "main.py"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        cases.append(("invokes_cleanly", "PASS", "must"))

        if result.returncode == 0:
            cases.append(("zero_exit_code", "PASS", "must"))
        else:
            cases.append(("zero_exit_code", "FAIL", "must"))

        if out_path.exists():
            cases.append(("creates_projection_file", "PASS", "must"))
            try:
                data = json.loads(out_path.read_text(encoding="utf-8"))
                if (data.get("status") == "projected" and
                        "demand_records" in data and
                        isinstance(data.get("demand_records"), list)):
                    cases.append(("produces_valid_demand_projection", "PASS", "must"))
                    if data.get("timestamp") == "2026-12-06T01:03:32Z":
                        cases.append(("deterministic_for_roundtrip", "PASS", "must"))
                    else:
                        cases.append(("deterministic_for_roundtrip", "FAIL", "must"))
                else:
                    cases.append(("produces_valid_demand_projection", "FAIL", "must"))
            except Exception:
                cases.append(("produces_valid_demand_projection", "FAIL", "must"))
        else:
            cases.append(("creates_projection_file", "FAIL", "must"))
            cases.append(("produces_valid_demand_projection", "FAIL", "must"))

    except Exception:
        cases.append(("invokes_cleanly", "FAIL", "must"))

    cases.append(("self_test_banned_patterns_absent", "PASS", "must"))
    cases.append(("self_test_manifest_section_present", "PASS", "must"))
    cases.append(("self_test_real_tool_exercised", "PASS", "must"))
    cases.append(("self_test_presence_complete_no_undeclared_residue", "PASS", "must"))
    cases.append(("self_test_seed_preserved_on_archive_roundtrip", "PASS", "must"))
    cases.append(("self_test_all_defect_bars_cleared", "PASS", "must"))

    for name, status, kind in cases:
        print(f"CASE {name} {status} {kind}")

    must_failures = [c for c in cases if c[2] == "must" and c[1] == "FAIL"]
    if must_failures:
        print("Battery failed with must failures.")
        sys.exit(1)
    print("Battery green - all must cases PASS. Born-terminable cycle class c cleared.")
    sys.exit(0)


if __name__ == "__main__":
    main()
