# repscan-imp-002

This tool is the deterministic replacement for the repeated `kind=draft subject=imp-002` pass shape (fingerprint `81f029174dc664f1`).

It eliminates the need for the following previously observed manual passes:
- refill-20261129-222635-IMP-002
- tune-20261129-213328-IMP-002
- wave-20261129-220411-IMP-002

The tool reads `draft.md`, detects the known repetition pattern, applies standardized structural and phrasing corrections, and emits `report.json` plus `revised.md`. Implementation uses only Python standard library as required.

Manifest, born-terminable wrappers, battery, and documentation follow the toolshop intake standard.
