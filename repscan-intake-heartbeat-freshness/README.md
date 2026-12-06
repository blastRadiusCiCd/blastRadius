# repscan-intake-heartbeat-freshness

This tool fully replaces the repeated `intake-heartbeat-freshness` activity pattern (fingerprint `599a06fa0c69d746`, 1187 occurrences).

## Purpose
Provides a deterministic, stdlib-only check of whether the repetition scanner intake heartbeat is fresh. The tool examines the mtime of a sentinel file (`intake_heartbeat.sentinel` by default, overridable via `$HEARTBEAT_PATH`).

- Fresh = mtime within the last 10 minutes (configurable via function argument).
- Returns structured JSON on stdout.
- Exits with code 0 only when fresh.

## Files
- `manifest.json` — promotion pipeline metadata
- `freshness.py` — production entry point (stdlib only)
- `battery.py` — exhaustive behavioural test suite
- `presence.json`, `teardown.py`, `rebuild.py` — born-terminable standard wrappers
- `README.md` — this file

The tool is born-terminable per the charter and integrates with the phone destination for phone-side consumption.
