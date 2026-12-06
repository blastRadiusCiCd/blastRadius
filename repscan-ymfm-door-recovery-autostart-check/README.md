# repscan-ymfm-door-recovery-autostart-check

This tool replaces the repeated `ymfm-door-recovery-autostart-check` pattern (fingerprint `8d194089ace18eb7`) that has appeared in three occurrences across ymfm door and queue logs, specifically in `door-watch-L4`, `door-watch-L6`, and `door-watch-L7` passes.

It implements a deterministic, stdlib-only check that evaluates whether a YMFM door recovery with autostart is required, returning clear status strings and corresponding exit codes.

## Files

- `manifest.json` — promotion pipeline metadata
- `check.py` — main entry point (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` — born-terminable lifecycle wrappers
- `battery.py` — exercises real tool behaviour with multiple state scenarios
- `README.md` — this file

The tool is now available for deterministic use in the repetition scanner intake pipeline.
