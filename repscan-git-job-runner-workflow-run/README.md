# repscan-git-job-runner-workflow-run

This tool replaces the repeated manual processing pattern `kind=git-activity subject=git-job-runner-workflow-run fingerprint=9cf6e7905810213c` that has appeared in 18 distinct runs (examples: run-46320204834, run-46320177863, ...).

It implements a deterministic, stdlib-only intake processor that normalizes GitHub `workflow_run` events (particularly those involving job runners) into a canonical activity record for the repetition scanner pipeline.

## Files

- `manifest.json` – promotion metadata
- `main.py` – entry point (normalization logic)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle wrappers
- `battery.py` – live behavioural test suite
- `README.md` – this file

The tool feeds its output to the `phone` destination as specified by the manifest.
