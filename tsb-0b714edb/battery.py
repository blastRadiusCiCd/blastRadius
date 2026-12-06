#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def create_test_log(entries, path):
    """Write synthetic JSONL log for testing."""
    with open(path, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")


def run_scan(log_path: Path, output_path: Path) -> dict:
    """Invoke exactly as the manifest does."""
    cmd = ["python3", "scan.py", "--log", str(log_path), "--output", str(output_path)]
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=10)
        if output_path.exists():
            with open(output_path, encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return None


def main() -> int:
    cases = []
    tool_dir = Path(__file__).parent.resolve()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        log_path = tmp / "test_activity.jsonl"
        result_path = tmp / "scan_result.json"

        # CASE 1: matching maintenance-rework entry (must pass)
        matching = [{
            "kind": "maintenance-rework",
            "subject": "tsb-0b714edb",
            "pass": "gate review",
            "fingerprint": None
        }]
        create_test_log(matching, log_path)
        data = run_scan(log_path, result_path)
        if (data and data.get("status") == "pass" and
                data.get("occurrences", 0) >= 1 and data.get("threshold_met")):
            cases.append(("with-match", "PASS", "must"))
        else:
            cases.append(("with-match", "FAIL", "must"))

        # CASE 2: no matching entries (must pass)
        non_matching = [{"kind": "other", "subject": "different-tool"}]
        create_test_log(non_matching, log_path)
        data = run_scan(log_path, result_path)
        if (data and data.get("status") == "insufficient_data" and
                data.get("occurrences", 0) == 0):
            cases.append(("no-match", "PASS", "must"))
        else:
            cases.append(("no-match", "FAIL", "must"))

        # CASE 3: missing log file (optional)
        data = run_scan(tmp / "nonexistent.jsonl", result_path)
        if data and data.get("status") == "error":
            cases.append(("error-handling", "PASS", "opt"))
        else:
            cases.append(("error-handling", "FAIL", "opt"))

    # Emit exactly one CASE line per test
    all_must_pass = True
    for name, outcome, kind in cases:
        print(f"CASE {name} {outcome} {kind}")
        if kind == "must" and outcome == "FAIL":
            all_must_pass = False

    return 0 if all_must_pass else 1


if __name__ == "__main__":
    sys.exit(main())
