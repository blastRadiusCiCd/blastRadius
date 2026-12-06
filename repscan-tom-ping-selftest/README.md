# repscan-tom-ping-selftest

This tool replaces the repeated tom-activity pattern `kind=tom-activity subject=tom-ping-selftest fingerprint=99294f96cc527625` (4 occurrences observed in courier-L3 through courier-L6).

It implements a deterministic self-test ping that satisfies the original dispatch shape while being fully born-terminable and exercisable via `battery.py`. The tool is promoted with `destinations=["phone"]` and `author_seat="grok"`.

## Files

- `manifest.json` — promotion contract
- `entry.py` — stdlib-only implementation
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable lifecycle
- `battery.py` — real-behaviour validation

All code adheres to toolshop standards. No external dependencies.
