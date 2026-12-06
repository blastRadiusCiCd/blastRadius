# repscan-ymfm-feed-fault-blocked

This tool replaces the repeated manual probe, check, and fault-handling passes for the `ymfm-feed-fault-blocked` pattern.

**Replaced Pattern**
- Kind: `ymfm-activity`
- Subject: `ymfm-feed-fault-blocked`
- Fingerprint: `ee7f199d6152851e`
- Occurrences: 8 (observed in ymfm door and queue logs)
- Manual passes replaced: ymfm-queue-L1, ymfm-queue-L2, ymfm-queue-L3, ymfm-queue-L4, ymfm-queue-L5

The tool produces a standardized `report.json` and routes notification to the phone destination per its manifest. It is built to the born-terminable standard.

**Files**
- `manifest.json` – promotion metadata
- `main.py` – deterministic entry point (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable wrappers
- `battery.py` – live behaviour test
