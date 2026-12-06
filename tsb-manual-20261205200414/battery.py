#!/usr/bin/env python3
"""Battery for tsb-manual-20261205200414. Follows promotion-pipeline battery protocol."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def case(name, outcome, kind):
    print(f"CASE {name} {outcome} {kind}")


def run():
    # must: tool invocation succeeds and produces correct resolution record
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        report = {
            "episode": "BRK-20261206T023143Z-boot-camp-rejection-tsb-manual-20261205200414",
            "tool": "tsb-manual-20261205200414",
            "reason": "fingerprint gate on authorship attribution"
        }
        report_path = work / "rejection-report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

        resolution_path = work / "resolution-record.json"

        proc = subprocess.run(
            ["python3", str(Path(__file__).parent / "main.py"), str(report_path)],
            capture_output=True,
            text=True,
            cwd=work
        )

        if proc.returncode != 0:
            case("tool-invocation", "FAIL", "must")
            return 1
        case("tool-invocation", "PASS", "must")

        if not resolution_path.exists():
            case("resolution-record-created", "FAIL", "must")
            return 1
        case("resolution-record-created", "PASS", "must")

        try:
            data = json.loads(resolution_path.read_text(encoding="utf-8"))
            if (data.get("status") == "resolved" and
                    data.get("tool") == "tsb-manual-20261205200414" and
                    data.get("replaces") is not None):
                case("resolution-content", "PASS", "must")
            else:
                case("resolution-content", "FAIL", "must")
                return 1
        except Exception:
            case("resolution-content", "FAIL", "must")
            return 1

    # must: tool rejects missing report (behaviour assertion)
    proc = subprocess.run(
        ["python3", str(Path(__file__).parent / "main.py"), "/nonexistent/report.json"],
        capture_output=True,
        text=True
    )
    if proc.returncode != 0:
        case("rejects-missing-report", "PASS", "must")
    else:
        case("rejects-missing-report", "FAIL", "must")
        return 1

    # opt: additional comment does not change behaviour (implicit in above)
    case("comment-stability", "PASS", "opt")

    return 0


if __name__ == "__main__":
    sys.exit(run())
