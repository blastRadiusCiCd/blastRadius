# repscan-util-pen-idle-legal

This tool deterministically resolves the repeated `util-pen-idle-legal` pattern identified by the repetition scanner.

## What it replaces
- **Repeated pattern**: `kind=utilization-activity subject=util-pen-idle-legal fingerprint=dfae7f085350de7a`
- **Occurrences seen**: 138
- **Manual passes replaced**: util-L8, util-L9, util-L10, util-L11, util-L12

It implements a fixed policy: pending idle utilization that has reached legal clearance is automatically approved. No further human review is required.

## Files
- `manifest.json` — promotion pipeline metadata
- `run.py` — deterministic resolver (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` — born-terminable lifecycle
- `battery.py` — live behavioural test exercising real input/output contract
- `README.md` — this file

## Usage
```bash
python3 run.py --input flagged_activities.jsonl --output resolutions.jsonl
```

The tool is promoted to the phone destination and will be invoked by the utilization activity pipeline when the matching fingerprint appears.
