#!/usr/bin/env python3
"""
Transcript Audit Extension

Reads phone-side chat transcripts and emits defect records for index-read-first
violations, view-bypass (mechanical detection), and extensible rules.
Only stdlib. Deterministic.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def load_transcript(path: Path) -> List[Dict[str, Any]]:
    """Load transcript. Supports monolithic JSON array or JSONL."""
    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
        if not content:
            return []
        if content.startswith("["):
            return json.loads(content)
        # JSONL
        data = []
        for line in content.splitlines():
            line = line.strip()
            if line:
                data.append(json.loads(line))
        return data


def is_index_read_first(turn: Dict[str, Any]) -> bool:
    tool_calls = turn.get("tool_calls", [])
    if not tool_calls:
        return True  # turns with no tool action are out of scope
    first = tool_calls[0].get("tool_name", "").lower()
    return first.startswith("rules-index") or first in ("read-rules", "index-read")


def detect_view_bypass(turn: Dict[str, Any]) -> bool:
    """Mechanical part only: lookup calls + no journalist + status-like question."""
    tool_calls = turn.get("tool_calls", [])
    if not tool_calls:
        return False

    has_journalist = any(
        any(term in call.get("tool_name", "").lower() for term in ("journalist", "view"))
        for call in tool_calls
    )
    if has_journalist:
        return False

    has_direct_lookup = any(
        any(term in call.get("tool_name", "").lower() for term in ("read", "grep", "file", "cat", "open"))
        for call in tool_calls
    )
    if not has_direct_lookup:
        return False

    question = turn.get("question", "").lower()
    status_keywords = ("status", "how many", "current", "remaining", "progress", "count", "what is")
    return any(kw in question for kw in status_keywords)


CHECK_REGISTRY = {
    "index-read-first": {
        "function": lambda t: not is_index_read_first(t) and bool(t.get("tool_calls")),
        "description": "First tool action per turn was not a rules-index read",
        "severity": "high",
    },
    "view-bypass": {
        "function": detect_view_bypass,
        "description": "Direct file lookup without Journalist view on status-like question (mechanical detection)",
        "severity": "medium",
    },
}


def audit_transcript(transcript: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    defects = []
    for turn in transcript:
        turn_id = turn.get("id", "unknown")
        timestamp = turn.get("timestamp") or datetime.now().isoformat()

        for check_name, spec in CHECK_REGISTRY.items():
            if spec["function"](turn):
                defect = {
                    "defect_id": f"{check_name}-{turn_id}",
                    "turn_id": turn_id,
                    "timestamp": timestamp,
                    "check": check_name,
                    "severity": spec["severity"],
                    "description": spec["description"],
                    "evidence": {
                        "question": turn.get("question", ""),
                        "tool_calls": turn.get("tool_calls", []),
                        "note": "View-bypass judgments require the evidence checker (frame v3)"
                    }
                }
                defects.append(defect)
    return defects


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit phone-side transcript for compliance defects")
    parser.add_argument("--transcript", type=Path, required=True,
                       help="Path to phone-side transcript (JSON or JSONL)")
    parser.add_argument("--output", type=Path, default=Path("defects.json"),
                       help="Output defects file")
    args = parser.parse_args()

    try:
        transcript = load_transcript(args.transcript)
        defects = audit_transcript(transcript)

        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(defects, f, indent=2)

        print(f"Audit complete. {len(defects)} defect(s) written to {args.output}")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
