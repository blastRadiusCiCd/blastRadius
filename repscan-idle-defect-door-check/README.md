# repscan-idle-defect-door-check

This tool replaces the repeated `idle-defect-door-check` activity (fingerprint `14de9f2fabd689ce`, 288 occurrences) that was previously performed by hand inside `keep-working@` agent ticks.

## Purpose
Provides a deterministic, born-terminable implementation of the idle defect door check. When the system is idle, the tool inspects the monitored door for defects and emits standardized JSON. The manifest routes output to the phone destination when required.

## Files
- `manifest.json` – promotion pipeline metadata
- `entry.py` – stdlib-only implementation of the check
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable standard wrappers
- `battery.py` – exercises real tool behavior
- `README.md` – this file

The tool is located at `toolshop/intake/repscan-idle-defect-door-check/`.
