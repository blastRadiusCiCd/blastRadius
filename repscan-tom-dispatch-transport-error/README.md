# repscan-tom-dispatch-transport-error

This tool replaces the repeated manual courier passes required for the deterministic pattern `kind=tom-activity subject=tom-dispatch-transport-error fingerprint=f69956958f1f60be`.

## What it replaces
- courier-L3
- courier-L4
- courier-L5
- courier-L77
- courier-L78

Six occurrences have been observed. This tool implements a stable, auditable resolution (retry + phone notification) that eliminates the need for those manual passes going forward.
