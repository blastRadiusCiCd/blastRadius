# repscan-rex-defect-name-form-invalid

This tool replaces the repeated pen-output passes that processed
`rex-defect-name-form-invalid` artifacts (27 occurrences in the latest
snapshot, deterministic fingerprint `9a8ebca62bada237`).

It implements a single, deterministic normalization step that maps
all observed invalid name forms (DEFECT-NAME_FORM_INVALID, mixed-case,
underscore, etc.) into the canonical identifier and emits a structured
report suitable for batching or pre-validation on the phone side.

**Replaces** all ad-hoc logic previously embedded in:
- pen-output:DEFECT-NAME_FORM_INVALID-ARCH-000070-PACKAGE.txt.json
- pen-output:DEFECT-NAME_FORM_INVALID-ARCH-000070.arch.txt.meta.json.json
(and the 25 sibling occurrences).

The tool tree is born-terminable and satisfies the full promotion
pipeline (manifest validation, fingerprint cleanliness, battery
protocol, and cycle test).
