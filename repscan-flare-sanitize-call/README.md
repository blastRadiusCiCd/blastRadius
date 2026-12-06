# repscan-flare-sanitize-call

This tool provides a deterministic, cacheable replacement for the repeated FLARE activity pattern `kind=flare-activity subject=flare-sanitize-call fingerprint=947fc4a5e327e0de` (206 occurrences).

## What it replaces

All previous ad-hoc implementations in:
- call-log-L3
- call-log-L5
- call-log-L6
- call-log-L7
- call-log-L10856
- ...

The tool normalizes whitespace, removes control characters, produces a stable fingerprint, and outputs structured JSON. It is born-terminable and uses only the Python standard library in `entry.py`.

See `battery.py` for live validation of the exact behaviour now provided by this tool.
