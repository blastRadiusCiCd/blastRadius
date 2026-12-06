# repscan-git-dispatch-job-commit

This tool provides a deterministic, born-terminable, battery-tested replacement for the recurring `git-dispatch-job-commit` processing shape (fingerprint `021ca2d7c7c749a9`).

## What it replaces
It eliminates the 18 prior ad-hoc implementations seen in:
- commit-dc3902c3
- commit-ff11a624
- commit-dd3680d5
- commit-05140f62
- commit-3518eb30
(and 13 others)

The tool normalizes raw GitHub dispatch/workflow events containing job commit data into the canonical repetition-scanner intake record.

## Files
- `manifest.json` – promotion metadata
- `main.py` – deterministic normalization (stdlib only)
- `presence.json` + `rebuild.py` + `teardown.py` – born-terminable wrappers
- `battery.py` – exercises real normalization behaviour
- `README.md` – this file

Part of the `toolshop/intake/` family. Phones normalized records downstream.
