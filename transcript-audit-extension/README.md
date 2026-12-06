# transcript-audit-extension

This tool replaces all instances of the repeated manual pass `tsb-manual-20261204182331`.

## Purpose

Reads a phone-side chat transcript and emits a machine-readable `defects.json` containing every rule violation for:
- index-read-first misses (first tool action per turn must be a rules-index read)
- view-bypass (mechanical part only: question turn + direct lookup calls (read/grep/file) + no journalist view call)
- any additional checks registered in `CHECK_REGISTRY`

Judgment residue for "was the question a view-domain question" is explicitly left to the evidence checker (frame v3).

**Transcript source of record**: JSON/JSONL exports from the phone-side logging substrate (`/logs/phoenix/transcripts/`).

**Defect record format** (stable):
```json
{
  "defect_id": "check-turn-123",
  "turn_id": "turn-123",
  "timestamp": "2026-12-04T20:15:22Z",
  "check": "index-read-first",
  "severity": "high",
  "description": "First tool action was not a rules-index read",
  "evidence": {
    "question": "...",
    "tool_calls": [...],
    "note": "View-bypass judgments require the evidence checker (frame v3)"
  }
}
```

**Hand-verifiable sample**: the 2026-12-04 evening voice call transcript (contains both compliant turns and known direct-read bypass turns).

The tool is born-terminable, read-only, and uses only stdlib.

See `battery.py` for live behaviour tests and `audit_transcript.py` for the check registry.
