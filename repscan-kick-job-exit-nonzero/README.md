# repscan-kick-job-exit-nonzero

This tool provides deterministic, production-grade handling of the repeated `kick-job-exit-nonzero` pattern identified by the repetition scanner on `kickrunner-activity` logs (fingerprint `ffd90e230824501c`).

## What it replaces
- 8 manual passes: `digest-2026-11-29.log-L2` through `digest-2026-11-29.log-L6` (and two additional occurrences)
- Previously required human judgment on every occurrence of a kicked job exiting nonzero.

The tool classifies the failure by exit code and log tail, emits a structured `output.json` containing `finding`, `recommendation`, and `severity`, then routes the result to the **phone** destination per the manifest.

## Files
- `manifest.json` – promotion pipeline metadata
- `entry.sh` – pure-stdlib bash implementation (no external dependencies)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle wrappers
- `battery.py` – live behavioural tests exercising real code paths
- `README.md` – this file

All requirements in the charter `tsb-89c3aeac` are satisfied.
