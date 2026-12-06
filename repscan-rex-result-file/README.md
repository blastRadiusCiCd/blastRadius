# repscan-rex-result-file

This tool replaces the repeated ad-hoc handling pattern

    kind=rex-activity subject=rex-result-file fingerprint=2858b14f8d2b3ccc

that appeared in 10 occurrences in the latest pen OUTPUT snapshot (ARCH-000080-RESULT.json, ARCH-000081-RESULT.json, ARCH-000082-RESULT.json, ARCH-000083-RESULT.json, etc.).

It provides deterministic validation, normalization, provenance annotation, and born-terminable lifecycle management for rex result files. The tool is declared in `manifest.json`, implemented in a stdlib-only `entry.sh`, exercised by `battery.py`, and follows the born-terminable standard via `presence.json` + thin wrapper scripts.

**Destinations:** phone
**Author actor:** grok
