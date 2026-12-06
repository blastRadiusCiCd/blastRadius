# weights-fix-route-hint-ladder

This tool replaces the repeated manual passes of kind=`ladder-ratification-2026-11-29` with subject=`weights-fix-route-hint-ladder`.

## Purpose

Implements **W-FIX-3**: forces the `route_hint` ladder constraint to the correct **R-default-P** ordering (`tools>free>grok>phoenix-last` plus 4 capped phoenix-only classes) instead of the incorrect 19:11 ordering. It records S1 and S10.

The tool is deterministic, depends only on the Python standard library, follows the born-terminable standard, and ships to the phone destination.

## Files

- `manifest.json` – promotion pipeline metadata
- `main.py` – entry point implementing the fix
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable compliance
- `battery.py` – live behavioural test exercising the real fix logic
