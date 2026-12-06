#!/usr/bin/env python3
"""
Rules Index Compliance Audit (v1)

Processes Phoenix transcripts per the tsb-manual-20261204175409 charter.
No agent judgment is used in the scoring path.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def is_rules_index_read(tool_call: Any) -> bool:
    """Return True iff the tool_call constitutes a read of the rules index."""
    if not isinstance(tool_call, dict):
        return False

    tool_name = str(tool_call.get("tool", "")).lower()
    params = tool_call.get("params") or tool_call.get("arguments") or {}

    path = str(params.get("path", "") or params.get("file", "") or params.get("target", ""))
    index_names = {"rules-index.json", "rules_index.json", "rules-index", "built-index.json"}

    if any(name in path for name in index_names):
        if any(k in tool_name for k in ("read", "get", "load", "fetch", "cat")):
            return True
    return False


def load_transcript(path: Path) -> List[Dict]:
    """Load transcript. Only JSON arrays or objects with a 'turns' key are supported in v1."""
    if not path.exists():
        raise FileNotFoundError(f"Transcript not found: {path}")

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("turns") or data.get("records") or data.get("entries", [data])
    raise ValueError(f"Unsupported transcript format in {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Rules Index Compliance Audit")
    parser.add_argument("--transcript", required=True, type=Path,
                       help="Path to Phoenix transcript (JSON)")
    parser.add_argument("--ledger", default="compliance-ledger.json", type=Path,
                       help="Output ledger path")
    parser.add_argument("--defects", default="phoenix-defects.log", type=Path,
                       help="Output defects log path")
    args = parser.parse_args()

    turns = load_transcript(args.transcript)

    ledger: List[Dict] = []
    defects: List[Dict] = []
    scored = 0
    passed = 0

    for turn in turns:
        turn_id = turn.get("turn_id", "unknown")
        ts = turn.get("timestamp", datetime.now().isoformat())

        tool_calls = turn.get("tool_calls") or turn.get("actions") or turn.get("tool_call", [])

        if not tool_calls:
            ledger.append({
                "turn_id": turn_id,
                "timestamp": ts,
                "verdict": "OUT_OF_SCOPE",
                "note": "No tool action in turn"
            })
            continue

        first_call = tool_calls[0] if isinstance(tool_calls, list) else tool_calls
        compliant = is_rules_index_read(first_call)

        verdict = "PASS" if compliant else "MISS"
        entry = {
            "turn_id": turn_id,
            "timestamp": ts,
            "verdict": verdict,
            "first_tool": first_call.get("tool") if isinstance(first_call, dict) else str(first_call)
        }

        ledger.append(entry)

        if compliant:
            passed += 1
        else:
            defects.append(entry)

        scored += 1
        running_pct = round((passed / scored) * 100, 2) if scored > 0 else 0.0
        entry["running_compliance_pct"] = running_pct

    final_pct = round((passed / scored) * 100, 2) if scored > 0 else 0.0

    # Write ledger
    with open(args.ledger, "w", encoding="utf-8") as f:
        json.dump({
            "audit_date": datetime.now().isoformat(),
            "transcript": str(args.transcript),
            "total_scored_turns": scored,
            "passes": passed,
            "compliance_percentage": final_pct,
            "turns": ledger
        }, f, indent=2)

    # Write defects in phoenix defect log format
    with open(args.defects, "w", encoding="utf-8") as f:
        f.write("# Phoenix Defect Log - Rules Index Compliance Audit\n")
        f.write(f"generated: {datetime.now().isoformat()}\n")
        f.write(f"transcript: {args.transcript}\n")
        f.write(f"total_misses: {len(defects)}\n\n")
        for d in defects:
            f.write(f"DEFECT ACT:00000004 TURN:{d['turn_id']} TS:{d['timestamp']}\n")
            f.write("RULE: RULE-PHX-003\n")
            f.write("DESCRIPTION: First tool action of turn was not a read of the rules index (~/indexes/rules-index.json or successor)\n")
            f.write(f"EVIDENCE: first_tool={d.get('first_tool', 'N/A')}\n\n")

    print(f"Audit complete. Scored: {scored}  PASS: {passed}  Compliance: {final_pct}%")
    print(f"Ledger: {args.ledger}")
    print(f"Defects: {args.defects} ({len(defects)} MISS entries)")


if __name__ == "__main__":
    main()
