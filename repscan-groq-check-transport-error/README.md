# repscan-groq-check-transport-error

This tool replaces the repeated manual passes `courier-L100`, `courier-L103`, `courier-L111`, `courier-L112`, and `courier-L113` on checker-activity events having:

- `subject=groq-check-transport-error`
- `fingerprint=aaa54e86c84a493f`

It provides deterministic classification (retryable/fatal/unknown), applies appropriate chunk sizes per class, and emits properly batched results for downstream consumption by the repetition scanner pipeline.

## Files

- `manifest.json` – promotion pipeline metadata
- `entry.py` – deterministic processor (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle
- `battery.py` – live behavioural test suite
- `README.md` – this file

## Usage

```bash
python3 entry.py < events.jsonl
# or
python3 entry.py events.jsonl
```

Output is a structured JSON report containing classified batches and a processing summary.
