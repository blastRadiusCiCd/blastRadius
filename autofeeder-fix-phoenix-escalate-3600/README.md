# autofeeder-fix-phoenix-escalate-3600

This tool is the deterministic replacement for the repeated
`kind=ladder-ratification-2026-11-29` / `subject=autofeeder-fix-phoenix-escalate-3600`
passes.

## Purpose

Implements AF-FIX-4: Sets `PHOENIX_ESCALATE_S` default from 86400s to 3600s
(1 hour) for all JUDGMENT-marker items. Records S12.

The tool is born-terminable, uses only stdlib, ships to the phone destination,
and produces structured machine-readable output for the promotion pipeline.

## Files

- `manifest.json` — pipeline metadata
- `main.py` — entrypoint implementing the fix
- `presence.json`, `teardown.py`, `rebuild.py` — born-terminable contract
- `battery.py` — live behavioural test suite
- `README.md` — this file

All prior manual passes are obsoleted by this tool.
