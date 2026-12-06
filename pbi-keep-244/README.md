# pbi-keep-244

Replaces the repeated manual pass `tsb-manual-20261204170000-244` (TMDL serialization + Git diff review before merging a Power BI requirements change).

Implements the complete process defined in JEWEL-SPEC-244:

- Inventory of model artifact and signed requirements-change record
- Deterministic TMDL serialization (pinned serializer, sorted output, hash recorded)
- Git diff of TMDL vs merge base
- Explicit reviewer mapping of every diff hunk to the change record
- Approval gating (no approval = no merge)
- Post-merge re-serialization check (must match reviewed TMDL byte-for-byte)

See `manifest.json` for contract, `keep.py` for implementation, and `battery.py` for verified cases. The tool is born-terminable; `presence.json`, `teardown.py`, and `rebuild.py` satisfy the `bt-standard sha256:c8a6cc92567f`.

All operations are logged to `~/workspace/logs/pbi-keep-244.log`.
