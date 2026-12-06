# repscan-bus-seat-blocked

This tool provides a deterministic, production-grade replacement for the repeated `bus-seat-blocked` activity pattern (fingerprint `3a6476700a430a7b`).

## What it replaces
- All prior manual handling of this exact shape.
- 5 dashboard rows in the current snapshot exhibited this identical pattern.

The tool reads a bus activity event on stdin and emits a standardized resolution that acknowledges the block, clears it per policy, and restores service continuity. No further manual intervention is required when this fingerprint appears.

Part of the repetition-scanner suite, built to the born-terminable standard.
