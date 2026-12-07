# repscan-flare-chunks-call

This tool is the deterministic replacement for the high-frequency `flare-chunks-call` pattern identified by the repetition scanner.

## Background
- **Occurrences**: 57,401
- **Fingerprint**: `ba7dcca94c61a5cb`
- **Source**: repetition-scanner/flare-activity
- **Replaced passes**: call-log-L4, call-log-L12, call-log-L13, call-log-L14, call-log-L15

## Purpose
Provides a single, well-defined, cache-aware implementation for the `flare-chunks-call` shape. Eliminates repeated ad-hoc logic across the FLARE call log and enables future batching/pre-check optimizations.

## Interface

**Input** (JSON on stdin)
```json
{
  "kind": "flare-activity",
  "subject": "flare-chunks-call",
  "call_id": "fc-xxx",
  "chunks": [{"id": "...", "size": 4096}, ...],
  "fingerprint": "ba7dcca94c61a5cb",
  "cache_hit": true
}
```

**Output** (JSON on stdout)
```json
{
  "success": true,
  "tool": "repscan-flare-chunks-call",
  "call_id": "fc-xxx",
  "chunk_count": 2,
  "total_bytes": 12288,
  "fingerprint": "ba7dcca94c61a5cb",
  "cache_key": "flare:chunks:fc-xxx:ba7dcca94c61a5cb",
  "action": "cached",
  "replaces": "repeated call-log passes"
}
```

## Tool Tree Contents
- `manifest.json` – promotion pipeline metadata
- `entry.py` – production implementation (stdlib only)
- `battery.py` – behavioural tests exercising real logic
- `presence.json`, `teardown.py`, `rebuild.py`, `bt.py` – born-terminable lifecycle support
- `README.md` – this file

This tree fully satisfies the charter `tsb-1f2f19c3`.
