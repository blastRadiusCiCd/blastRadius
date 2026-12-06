# repscan-ghw-actions-run-success

This tool deterministically replaces the repeated manual ledger passes
(`ledger-L1`, `ledger-L3`, `ledger-L4`, `ledger-L5`, `ledger-L6`, ...)
for the GitHub worker activity shape:

- **kind**: `github-worker-activity`
- **subject**: `ghw-actions-run-success`
- **fingerprint**: `d73e33a5c088f899`

It consumes the standard GitHub `workflow_run` success payload, validates
the success condition, and emits standardized summary and metadata outputs.
The tool is part of the phone-bound deterministic intake pipeline.

**Manifest**: `manifest.json`  
**Entry**: `entry.py` (stdlib only)  
**Test**: `battery.py`
