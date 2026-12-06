# repscan-git-workflow-run-success

This tool is the deterministic replacement for the high-frequency `git-workflow-run-success` shape (fingerprint `9a008b13456ecb34`) that appeared 97 times in the repetition scanner backlog.

It ingests a GitHub `workflow_run` event (or webhook payload) where `conclusion` is `success` and emits a normalized, stable `git-activity` record suitable for the phone destination and downstream deduplication.

**Replaces**  
All previous ad-hoc handling of this exact pattern in the `repetition-scanner/git-activity` family.

**Files**
- `manifest.json` – pipeline metadata
- `entry.py` – deterministic normalization (stdlib only)
- `presence.json` + `rebuild.py` + `teardown.py` – born-terminable wrappers
- `battery.py` – live behaviour test
- `README.md` – this file

Part of the `toolshop/intake/` standardized intake tree.
