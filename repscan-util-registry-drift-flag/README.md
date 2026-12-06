# repscan-util-registry-drift-flag

This tool provides a deterministic, production-grade replacement for the repeated manual handling of the pattern:

`kind=utilization-activity subject=util-registry-drift-flag fingerprint=87e847620049cc55`

**Replaces** 138 prior passes (util-L8, util-L9, util-L10, util-L11, util-L12, and equivalents).

## Purpose
When registry state and observed utilization activity diverge, this tool:
- Detects both explicit `util-registry-drift-flag` markers and unregistered utilization subjects
- Produces a structured drift report (JSON)
- Emits a clear status code and line to stderr
- Routes notification to phone per the manifest

The logic is contained in `entry.py` (stdlib only) and is exercised by `battery.py`. The tool follows the born-terminable lifecycle pattern (`presence.json`, `rebuild.py`, `teardown.py`).

**Author**: grok (per manifest)
