# repscan-pen-seen-watermark-record

This tool is the deterministic replacement for the repeated `phoenix-activity` 
passes with `subject=pen-seen-watermark-record` and 
`fingerprint=e53d2d238dabd7d4`.

It was observed 971 times in the activity log. Each occurrence 
previously consumed a paid agent tick. This tool eliminates that recurring work.

## Specification

See `manifest.json` for the formal contract (inputs, outputs, invoke signature,
promotion pipeline fields, and destinations).

## Behaviour

- Accepts `--pen-id` and `--watermark-id` (timestamp is optional).
- Produces a stable JSON record on stdout.
- Creates a deterministic artifact under `records/` to satisfy the 
  born-terminable contract.
- Fully idempotent: identical inputs always produce identical outputs and artifacts.
- Uses only Python stdlib.

## Files

- `record.py` — entry point
- `manifest.json` — promotion metadata
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable implementation
- `battery.py` — live behaviour tests
- `README.md` — this file

This tree fully satisfies the charter `tsb-7b69814d`.
