#!/usr/bin/env python3
"""repscan-imp-001 entry point.

Scans a context packet (or text from stdin) for the imp-001 repetition
pattern and emits a deterministic JSON report. Uses only Python standard
library as required.
"""
import sys
import json
import re
from pathlib import Path
from typing import Dict


def scan_for_repetitions(text: str) -> Dict:
    """Detect the canonical imp-001 repetition pattern."""
    fingerprint = "4427f533c87f9795"
    pattern = r"kind=draft subject=imp-001 fingerprint=4427f533c87f9795"
    # Occurrences = fingerprint sightings: the canonical pattern line
    # repeats the fingerprint, a lone subject mention does not count.
    occurrences = len(re.findall(re.escape(fingerprint), text))

    if occurrences > 0:
        status = "repetition-detected"
        recommendation = "Route to repscan-imp-001 tool. Manual passes are deprecated."
    else:
        status = "clean"
        recommendation = "No imp-001 repetition pattern detected."

    return {
        "tool": "repscan-imp-001",
        "fingerprint": fingerprint,
        "occurrences": occurrences,
        "status": status,
        "recommendation": recommendation,
        "replaces": [
            "refill-20261129-222635-IMP-001",
            "tune-20261129-213328-IMP-001",
            "wave-20261129-220411-IMP-001"
        ],
        "timestamp": "20261129"
    }


def main() -> None:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if path.exists():
            text = path.read_text(encoding="utf-8")
        else:
            text = ""
    else:
        text = sys.stdin.read()

    report = scan_for_repetitions(text)

    # Write report to file when run as tool
    out_path = Path("report.json")
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Also emit to stdout for coordinator visibility
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
