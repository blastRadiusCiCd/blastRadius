# repscan-flare-transport-error

This tool is the deterministic replacement for the repetitive FLARE activity log pattern:

- **kind**: `flare-activity`
- **subject**: `flare-transport-error`
- **fingerprint**: `a744db99889ee510`

It has appeared in 1516 call-log passes (examples: L13, L15, L21, L25, L127, ...).

## Purpose
Provides a single, cacheable, born-terminable tool that batches, deduplicates, summarizes, and emits phone notifications for this exact shape instead of repeated manual analysis.

## Files
- `manifest.json` — declares promotion pipeline metadata
- `entry.py` — pure-stdlib deterministic processor (entry point)
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable compliance
- `battery.py` — exercises real behavior with assertions
- `README.md` — this file

All requirements from charter `tsb-17312fe1` are implemented.
