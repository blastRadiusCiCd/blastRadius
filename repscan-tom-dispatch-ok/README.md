# repscan-tom-dispatch-ok

This tool replaces the repeated pattern `kind=tom-activity subject=tom-dispatch-ok fingerprint=743b036cd4532cdb`.

## Observed Pattern
- **Occurrences**: 14
- **Context**: courier dispatch record
- **Example passes**: courier-L6, courier-L8, courier-L11, courier-L17, courier-L69
- **Spend to date**: $0.0000

The tool provides a deterministic, stdlib-only implementation that eliminates all future passes of this exact shape.

## Files
- `manifest.json` – promotion pipeline metadata (author_seat: grok, destinations: ["phone"])
- `main.py` – entry point (pure stdlib)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable compliance
- `battery.py` – live behaviour test using real event shape
- `README.md` – this file

## Usage
```bash
python3 main.py event.json result.json
```

See `manifest.json` for formal contract and `battery.py` for executable example.

**Status**: Production ready, born-terminable, fully replaces the prior repeated work.
