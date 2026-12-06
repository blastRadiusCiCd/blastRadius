# repscan-git-batteries-workflow-run

This tool replaces the repeated `kind=git-activity subject=git-batteries-workflow-run` shape (fingerprint `6cc291a473359469`) that occurred in 82 distinct passes.

It provides a deterministic, born-terminable implementation that normalizes workflow run events into a stable record with outcome classification.

## Files

- `manifest.json` – promotion metadata
- `entry.sh` – stdlib-only entrypoint (bash)
- `battery.py` – core normalization logic (Python 3 stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable lifecycle
- `README.md` – this file

## Usage

```bash
./entry.sh workflow-run-payload.json
# or
cat payload.json | ./entry.sh
```

Output is stable normalized JSON. The tool is intended for intake pipeline use and can be materialized on `phone`.
