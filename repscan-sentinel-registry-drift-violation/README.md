# repscan-sentinel-registry-drift-violation

This tool provides a deterministic, battery-tested replacement for the recurring manual `sentinel-activity` passes triggered by sentinel-registry-drift-violation events (fingerprint `0b43b14ea879506e`).

## What this tool replaces
- All proof-L1, proof-L2, and proof-L3 passes matching the repeated pattern identified by the repetition-scanner.
- 278 observed occurrences to date.

The tool reads a Sentinel report or activity log from stdin, applies deterministic classification logic using only the standard library, and emits structured JSON suitable for immediate routing to phone.

See `battery.py` for behavioural verification and `entry.py` for implementation details.
