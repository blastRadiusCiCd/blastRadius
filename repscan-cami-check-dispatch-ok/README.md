# repscan-cami-check-dispatch-ok

This tool is the deterministic replacement for the repeated `checker-activity` passes where `subject=cami-check-dispatch-ok` (fingerprint `93d454b6fafd1e93`). It has been observed 78 times in courier passes (L19–L23 and prior).

## Purpose

Provides a standardized, auditable intake point that:
- Validates the event shape
- Extracts business-critical identifiers (`dispatch_id`, `order_id`, `customer_id`)
- Performs lightweight verification
- Emits normalized JSON records for downstream consumption (phone destination)

Replaces all future manual repetition-scanner handling of this exact shape.

## Files

- `manifest.json` – promotion pipeline metadata
- `entry.py` – deterministic business logic (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable compliance wrappers
- `battery.py` – live behavioural test suite
- `README.md` – this file

Part of the Toolshop intake tree under `toolshop/intake/repscan-cami-check-dispatch-ok/`.

Charter: tsb-6d421013
