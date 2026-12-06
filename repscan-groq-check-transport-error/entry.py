#!/usr/bin/env python3
"""repscan-groq-check-transport-error entry point.

Deterministic processor for the exact repeated shape:
kind=checker-activity subject=groq-check-transport-error
fingerprint=aaa54e86c84a493f

Performs classification (retryable/fatal/unknown), applies appropriate
chunk sizes, and emits batched results. Uses only Python standard library.
"""

import sys
import json
from typing import Any, Dict, List


def classify_error(event: Dict[str, Any]) -> Dict[str, Any]:
    """Return deterministic classification and handling recommendation."""
    details = event.get("details", {})
    msg = str(details.get("error_message", "")).lower()

    if any(term in msg for term in ("timeout", "connection", "unreachable", "refused")):
        return {
            "classification": "retryable",
            "action": "exponential_backoff",
            "chunk_size": 5,
            "backoff_base_ms": 250
        }
    if any(term in msg for term in ("ssl", "certificate", "tls", "protocol")):
        return {
            "classification": "fatal",
            "action": "halt_and_escalate",
            "chunk_size": 1,
            "backoff_base_ms": 0
        }
    return {
        "classification": "unknown",
        "action": "manual_review",
        "chunk_size": 3,
        "backoff_base_ms": 1000
    }


def batch_events(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Group events by classification and apply chunking."""
    batches: Dict[str, List[Dict[str, Any]]] = {
        "retryable": [],
        "fatal": [],
        "unknown": []
    }

    for event in events:
        if (event.get("kind") != "checker-activity" or
            event.get("subject") != "groq-check-transport-error" or
            event.get("fingerprint") != "aaa54e86c84a493f"):
            continue

        analysis = classify_error(event)
        cls = analysis["classification"]

        batches[cls].append({
            "event": event,
            "analysis": analysis
        })

    summary = {
        "total_received": len(events),
        "processed": sum(len(v) for v in batches.values()),
        "retryable": len(batches["retryable"]),
        "fatal": len(batches["fatal"]),
        "unknown": len(batches["unknown"]),
        "recommended_strategy": (
            "Process retryable batches with backoff; "
            "escalate fatal errors immediately."
        )
    }

    return {
        "summary": summary,
        "batches": batches,
        "tool": "repscan-groq-check-transport-error",
        "fingerprint": "aaa54e86c84a493f"
    }


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("--help", "-h"):
        print("Usage: python entry.py [events.jsonl]")
        print("Reads JSON Lines of checker-activity events from stdin or file.")
        sys.exit(0)

    events: List[Dict[str, Any]] = []

    # Prefer file argument, otherwise stdin
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
    else:
        for line in sys.stdin:
            line = line.strip()
            if line:
                events.append(json.loads(line))

    result = batch_events(events)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
