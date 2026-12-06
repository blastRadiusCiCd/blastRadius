# work-type-id-stamping

This tool replaces the repeated manual pass shape:

    kind=tool-build subject=work-type-id-stamping fingerprint=None

## Purpose
Implements the Robb ruling (2026-12-04) for canonical `work_type_id` stamping. Every work item that enters the system (or already exists) receives a stable ID allocated by the Work Type Index. Local kind strings remain untouched for compatibility; the canonical ID is added alongside.

## stamping points covered
- dispatcher manifests (kind → work_type_id validation)
- toolshop backlog (enqueue and ingest)
- Relay intake (record-append and burst-collect)
- courier (intake from FOR-<SEAT> naming)
- burst/vote drivers and queue mining

Unknown kinds are stamped `work_type_id=0`, `stamping_status=UNKNOWN` and routed to the break-filer. No item ever proceeds unstamped.

## Backfill
Safe append/supersede only. Original kind strings are preserved. The battery and future coverage checker treat unstamped items as findings.

## Files
- `manifest.json` — promotion metadata
- `stamp.py` — deterministic entry script (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable wrappers
- `battery.py` — live behavioural tests
- `README.md` — this file

Run `./battery.py` to verify correctness against the charter.
