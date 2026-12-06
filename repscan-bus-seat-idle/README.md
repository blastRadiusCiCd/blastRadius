# repscan-bus-seat-idle

This tool is the deterministic replacement for the recurring dashboard pattern `kind=bus-activity subject=bus-seat-idle` (fingerprint `8305610c3e4ecaa7`).

The tool reads a bus activity event, classifies idle duration, assigns an alert level, and emits a structured recommendation. All logic uses only Python stdlib. The tool follows the born-terminable standard.

## Files
- `manifest.json` — promotion pipeline metadata
- `main.py` — production entry point
- `battery.py` — live behaviour test
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable wrappers

