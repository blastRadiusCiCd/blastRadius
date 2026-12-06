# repscan-rex-return-bundle

This tool provides a deterministic, idempotent replacement for the recurring `rex-activity` / `rex-return-bundle` shape (fingerprint `543ac08120150d96`).

## What it replaces

It fully supplants the following repeated pattern observed **7 times** in the latest pen-output snapshot:

- **kind**: rex-activity
- **subject**: rex-return-bundle
- **fingerprint**: 543ac08120150d96

**Example occurrences**:
- pen-output:ARCH-000072-RETURN-BUNDLE.json
- pen-output:ARCH-000075-RETURN-BUNDLE-HELD.json
- pen-output:ARCH-000075-RETURN-BUNDLE-WIRING.json
- pen-output:ARCH-000076-RETURN-BUNDLE.json
- pen-output:ARCH-000078-RETURN-BUNDLE-DELTA.json

Instead of repeated manual passes, artifacts matching this shape are now routed through this tool, which performs validation, adds provenance, normalizes counts and status, and emits a clean artifact to the `phone` destination.

See `manifest.json` for the formal contract.
