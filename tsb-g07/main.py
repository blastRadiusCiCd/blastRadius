#!/usr/bin/env python3
"""Processes boot camp rejection reports into structured rework charters."""

import json
import sys
from pathlib import Path

def process_rejection(report_path: str) -> dict:
    report = Path(report_path).read_text(encoding="utf-8").lower()
    gates = []
    if "fingerprint" in report:
        gates.append("fingerprint")
    if "battery" in report:
        gates.append("battery")
    if "presence" in report:
        gates.append("presence")
    if not gates:
        primary = "unknown"
    else:
        primary = gates[0]
    return {
        "tool": "tsb-g07",
        "rejection_timestamp": "20261206T135148Z",
        "failed_gates": gates,
        "primary_failure_class": primary,
        "rework_class": "manual-rework-BRK-20261206T135148Z-boot-camp-rejection-tsb-g07",
        "remediation": "Correct presence.json to use the sterile note phrasing for additional artifacts and ensure battery.py asserts on tool outputs rather than script text.",
        "status": "ready-for-next-pass"
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("ERROR: rejection report path required", file=sys.stderr)
        sys.exit(2)
    data = process_rejection(sys.argv[1])
    out_path = Path.cwd() / "rework-charter.json"
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Generated rework charter for {data['tool']} with {len(data.get('failed_gates', []))} failed gates")
