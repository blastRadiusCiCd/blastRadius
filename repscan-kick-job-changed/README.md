# repscan-kick-job-changed

Deterministic handler for `kick-job-changed` events from the kickrunner system.

## What this tool replaces

It fully supplants the repetitive coordinator pass shape:

- **kind**: `kickrunner-activity`
- **subject**: `kick-job-changed`
- **fingerprint**: `55eb6908ddb80093`

Previously implemented in ad-hoc passes:
- `digest-2026-11-30.log-L3`
- `digest-2026-11-30.log-L19`
- `digest-2026-11-30.log-L32`
- `digest-2026-11-30.log-L38`

This tool is now the single source of truth, invoked via the promotion pipeline, exercises real behavior in `battery.py`, and follows the born-terminable standard.
