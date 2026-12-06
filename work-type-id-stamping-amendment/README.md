# work-type-id-stamping-amendment

This tool is the deterministic replacement for the repeated manual pass pattern `tsb-manual-20261204161857` (work-type-id-stamping).

## What it replaces
It fully supplants the ad-hoc manual stamping passes described in the original backlog job and its amendment (Robb ruling 2026-12-04 16:19 CST). Those passes are retired.

## Behavior
- The `work_type_id` travels **inside the payload envelope** on every hop (dispatch → actor → return → collection → filing → index).
- Downstream components **read** the ID from the payload; they never re-derive it from a local kind string.
- This intake tool only stamps payloads born *without* a `work_type_id` (legacy items and sitting-work backfill).
- New work is born already stamped because the dispatcher manifest requires the field and validates it against the work type index at creation.
- Rule: payload arriving with no `work_type_id` and no mappable `kind` receives `UNKNOWN` stamp + `break_filer: true`.

The tool is born-terminable, uses only stdlib, and ships to `phone`.
