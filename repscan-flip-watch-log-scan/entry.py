#!/usr/bin/env python3
"""Deterministic scanner for flip-watch-log-scan repetitions in activity logs.

Replaces manual keep-working passes with reproducible pattern detection using only stdlib.
"""
import sys
import json
import re
from pathlib import Path
from datetime import datetime


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: entry.py <activity_log_path> [output_path]", file=sys.stderr)
        return 1

    log_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("scan_report.json")

    if not log_path.exists():
        print(f"Error: input file {log_path} does not exist", file=sys.stderr)
        return 1

    content = log_path.read_text(encoding="utf-8")

    # Pattern matches the exact repeated shape from the backlog
    keep_working_re = re.compile(r'keep-working@(\d{8}-\d{4})-L(\d+)')
    matches = keep_working_re.findall(content)

    flips = []
    for ts, line_num in matches:
        flips.append({
            "timestamp": ts,
            "line": int(line_num),
            "type": "flip-watch-log-scan",
            "fingerprint": "77cbbd714a971b65"
        })

    report = {
        "tool": "repscan-flip-watch-log-scan",
        "scanned_file": str(log_path),
        "scan_time": datetime.now().isoformat(),
        "total_occurrences": len(flips),
        "flips": flips,
        "status": "complete",
        "replaces": "manual phoenix-activity flip-watch-log-scan passes"
    }

    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"repscan-flip-watch-log-scan: complete. Found {len(flips)} occurrences. Report written to {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
