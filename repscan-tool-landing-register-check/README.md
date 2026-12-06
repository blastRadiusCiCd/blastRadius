# repscan-tool-landing-register-check

This tool replaces the repetitive manual `tool-landing-register-check` operation (fingerprint `0aebe0cd80409834`) that appeared **410 times** inside paid phone-side agent ticks.

## Purpose
Provides a deterministic, stdlib-only check that verifies whether a tool landing has been correctly registered in the central phone-side registry. The tool can be invoked by agents, other tools, or the repetition scanner to eliminate human-style verification steps.

## Files
- `manifest.json` – promotion metadata
- `entry.py` – production implementation (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable compliance
- `battery.py` – live behavioural test suite
- `README.md` – this file

**Replaces:** `tool-landing-register-check` (subject=tool-landing-register-check)

**Author actor:** grok  
**Destinations:** phone
