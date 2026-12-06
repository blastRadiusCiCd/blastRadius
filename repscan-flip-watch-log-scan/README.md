# repscan-flip-watch-log-scan

This tool replaces the repeated `kind=phoenix-activity subject=flip-watch-log-scan` pattern (fingerprint `77cbbd714a971b65`) that occurred 451 times inside paid agent ticks.

## What it replaces
- All `keep-working@20261128-00xx-Lxxxx` passes performing manual flip-watch-log-scan operations.
- The non-deterministic, high-frequency human/AI judgment that is now fully automated.

## Behaviour
- Reads an activity log.
- Uses only stdlib (`re`, `pathlib`, `json`).
- Detects every `keep-working@...` marker associated with watch/log-scan flips.
- Emits a structured `scan_report.json` containing timestamps, line numbers, counts, and metadata.

Part of the repetition-scanner family. Born-terminable and battery-tested.
