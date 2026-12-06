# autofeeder-fix-dup-stuck-guard

This tool fully replaces the repeated manual passes previously performed under
`kind=ladder-ratification-2026-11-29` with `subject=autofeeder-fix-dup-stuck-guard`.

## Purpose
Implements AF-FIX-6 (Record S12):
- Content-hash duplicate guard
- Stuck >4h detector with page

The tool is deterministic, born-terminable, uses only stdlib in its entry point, and integrates into the promotion pipeline. When a violation is detected it exits non-zero and the framework pages the phone destination.

## Files
- `manifest.json` – pipeline metadata
- `guard.py` – production entry point (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable compliance
- `battery.py` – exercises real behaviour with synthetic state
