# repscan-scheduler-block-probe

This tool is the deterministic replacement for the high-frequency
`scheduler-block-probe` operation in the repetition scanner.

## Replaced Pattern

**440 occurrences** of:
- `kind=phoenix-activity`
- `subject=scheduler-block-probe` 
- `fingerprint=c90269f83f0cbe45`

Seen in passes such as:
- `backup-tools-report-rex-via-robb@20261127-1443-L920`
- `rex-queue-round-done-robb-photo-@20261127-2340-L1319`
- `lex-loop@20261128-0122-L1409`
- `mirror-the-work-system-section-a@20261128-0134-L1420`
- `keep-working@20261128-0147-L1444`
- and 435 similar passes.

All such operations must now invoke this tool.

## Tool Contract

- **Entry**: `probe.py` (stdlib only)
- **Outputs**: `probe_result.json` containing structured probe data
- **Born-terminable**: `presence.json`, `teardown.py`, `rebuild.py` (thin wrappers over `toolshop/born-terminable/bt.py`)
- **Validation**: `battery.py` exercises real behaviour
- **Manifest**: declares `author_seat: "grok"`, `destinations: ["phone"]`, and the `replaces` fingerprint

## Usage

```bash
python3 probe.py
```

Produces `probe_result.json` with deterministic probe outcome for downstream repetition scanner logic.
