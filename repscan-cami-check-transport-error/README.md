# repscan-cami-check-transport-error

This tool replaces the repeated `checker-activity` passes with the exact shape:

- **kind**: `checker-activity`
- **subject**: `cami-check-transport-error`
- **fingerprint**: `e1a068564cbd6824`

**Occurrences replaced**: 19  
**Spend to date on pattern**: $0.0000

The tool implements a fully deterministic, stdlib-only classifier that emits standardized, actionable resolutions for CAMI transport errors. It is born-terminable per the `toolshop/born-terminable/bt.py` standard.

## Files
- `manifest.json` – promotion pipeline metadata
- `main.py` – deterministic entry point (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable contract
- `battery.py` – live behavioural test suite
- `README.md` – this file

Invoke with a JSON activity record on stdin or as a filename argument.
