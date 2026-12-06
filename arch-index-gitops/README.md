# arch-index-gitops

This tool implements the GitOps pattern ratified in INDEX LOOP cycle 1 (IL-01) for the architecture claim index.

## Purpose
- Declarative claim sources live in git under `declarative_sources/`
- This tool is the sole generator of the consolidated claim index
- Drift is expressed as a deterministic diff against the golden index
- Replaces all occurrences of the manual pattern `kind=None subject=None fingerprint=None`

## Acceptance
Satisfies C-STRUCT-001 and C-DASH-001..006 with zero git-drift defects.

## Files
- `main.py` — reconciliation engine (stdlib only)
- `manifest.json` — promotion pipeline metadata
- `battery.py` — live behaviour test suite
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable lifecycle
- `README.md` — this file

## Usage
```bash
python main.py reconcile
python main.py drift
```

Part of the deterministic tool chain replacing ad-hoc index passes.
