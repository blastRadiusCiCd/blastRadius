# repscan-poker-attempt-started

This tool provides a deterministic, production-grade replacement for the repeating `poker-activity` / `poker-attempt-started` pattern (fingerprint `1c8ec42c961160d6`).

## What it replaces
- 38 occurrences of the poker shape
- All logic previously scattered across `poker-L1`, `poker-L3`, `poker-L4`, `poker-L7`, `poker-L9`, and similar passes
- Non-deterministic, hard-to-maintain pattern matching

The tool now consolidates recognition, payload extraction, and routing in a single, testable, stdlib-only implementation.

## Interface
- Reads one JSON event per line from stdin
- Emits structured JSON result to stdout
- Matching events are marked for `phone` delivery

See `battery.py` for the canonical specification of expected behaviour.
