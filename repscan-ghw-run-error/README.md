# repscan-ghw-run-error

This intake tool provides a deterministic, high-confidence classification and action recommendation for the repeated `github-worker-activity` events with `subject=ghw-run-error` and fingerprint `e3837a392c572002`.

## What it replaces

It completely replaces the following keeper passes:
- keeper-L1
- keeper-L3
- keeper-L29

## Behaviour

When the known fingerprint is detected, the tool emits a structured decision declaring the error transient (GitHub worker infrastructure), with action `retry` and confidence > 0.9. Unrecognized variants are escalated.

The tool uses only Python standard library, is born-terminable, and ships with a battery test exercising real behavior.
