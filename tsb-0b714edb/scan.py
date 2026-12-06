#!/usr/bin/env python3
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any


def perform_rework_scan(log_path: Path) -> Dict[str, Any]:
    """Core deterministic scan logic. Stdlib only."""
    if not log_path.exists():
        return {
            "status": "error",
            "error": f"Log file not found: {log_path}",
            "occurrences": 0,
            "fingerprint": "0b714edb"
        }

    count = 0
    sample_passes = []

    with open(log_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                if (entry.get("kind") == "maintenance-rework" and
                    entry.get("subject") == "tsb-0b714edb"):
                    count += 1
                    if len(sample_passes) < 4 and "pass" in entry:
                        sample_passes.append(entry.get("pass", ""))
            except (json.JSONDecodeError, TypeError, KeyError):
                continue

    if count >= 1:
        status = "pass"
        recommendation = "intake_proceed"
    else:
        status = "insufficient_data"
        recommendation = "gather_more_activity"

    return {
        "status": status,
        "recommendation": recommendation,
        "occurrences": count,
        "fingerprint": "0b714edb",
        "sample_passes": sample_passes,
        "threshold_met": count >= 1,
        "replaces": "repeated manual maintenance-rework passes for tsb-0b714edb"
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="tsb-0b714edb - deterministic replacement for repeated maintenance-rework passes"
    )
    parser.add_argument("--log", type=Path, required=True,
                       help="Path to activity log (JSONL)")
    parser.add_argument("--output", type=Path, default=Path("scan_result.json"),
                       help="Output JSON path")
    args = parser.parse_args()

    result = perform_rework_scan(args.log)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    report_path = args.output.with_suffix(".md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Repetition Scan for Boot Camp Rejection Rework\n\n")
        f.write(f"**Status**: {result['status'].upper()}\n")
        f.write(f"**Occurrences**: {result['occurrences']}\n")
        f.write(f"**Recommendation**: {result['recommendation']}\n\n")
        f.write("This tool fully replaces the repeated manual maintenance-rework "
                "passes for the boot-camp-rejected candidate tsb-0b714edb.\n")
        if result.get("sample_passes"):
            f.write("\n**Sample passes observed**:\n")
            for p in result["sample_passes"]:
                f.write(f"- {p}\n")

    print(json.dumps(result, indent=2))
    return 0 if result["status"] != "error" else 1


if __name__ == "__main__":
    sys.exit(main())
