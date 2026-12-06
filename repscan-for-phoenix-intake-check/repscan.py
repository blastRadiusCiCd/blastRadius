#!/usr/bin/env python3
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any


def perform_repscan(log_path: Path, fingerprint: str = "f65f0bdd133db035") -> Dict[str, Any]:
    """Core deterministic scan logic. Stdlib only."""
    if not log_path.exists():
        return {
            "status": "error",
            "error": f"Log file not found: {log_path}",
            "occurrences": 0,
            "fingerprint": fingerprint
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
                if (entry.get("kind") == "phoenix-activity" and
                    entry.get("subject") == "for-phoenix-intake-check" and
                    entry.get("fingerprint") == fingerprint):
                    count += 1
                    if len(sample_passes) < 4 and "pass" in entry:
                        sample_passes.append(entry["pass"])
            except (json.JSONDecodeError, TypeError, KeyError):
                continue

    # Decision logic derived from observed 961 occurrences in charter
    if count >= 900:
        status = "pass"
        recommendation = "intake_proceed"
    elif count >= 300:
        status = "monitor"
        recommendation = "continue_scanning"
    else:
        status = "insufficient_data"
        recommendation = "gather_more_activity"

    return {
        "status": status,
        "recommendation": recommendation,
        "occurrences": count,
        "fingerprint": fingerprint,
        "sample_passes": sample_passes,
        "threshold_met": count >= 961,
        "replaces": "tsb-5ae49855 manual passes"
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="repscan-for-phoenix-intake-check - deterministic replacement for repeated intake checks"
    )
    parser.add_argument("--log", type=Path, required=True,
                       help="Path to activity log (JSONL)")
    parser.add_argument("--fingerprint", type=str,
                       default="f65f0bdd133db035",
                       help="Fingerprint to match (default from charter)")
    parser.add_argument("--output", type=Path, default=Path("scan_result.json"),
                       help="Output JSON path")
    args = parser.parse_args()

    result = perform_repscan(args.log, args.fingerprint)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    report_path = args.output.with_suffix(".md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Repetition Scan for Intake Check\n\n")
        f.write(f"**Status**: {result['status'].upper()}\n")
        f.write(f"**Occurrences**: {result['occurrences']}\n")
        f.write(f"**Recommendation**: {result['recommendation']}\n\n")
        f.write("This tool fully replaces the 961 manual phoenix-activity passes "
                "identified in backlog job tsb-5ae49855.\n")
        if result.get("sample_passes"):
            f.write("\n**Sample passes observed**:\n")
            for p in result["sample_passes"]:
                f.write(f"- {p}\n")

    print(json.dumps(result, indent=2))
    return 0 if result["status"] != "error" else 1


if __name__ == "__main__":
    sys.exit(main())
