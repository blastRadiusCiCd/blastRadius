# autofeeder-fix-free-results-automation

This tool fully automates AF-FIX-3 (free-results return path) in the ladder ratification pipeline.

**What it replaces**

It replaces every previous repeated manual pass having:

- kind=`ladder-ratification-2026-11-29`
- subject=`autofeeder-fix-free-results-automation`

Previously, after the free-tier adapters wrote their `free-results.jsonl` files, a human had to manually consolidate, deduplicate, place the canonical file, and create the S12 marker. This tool performs the entire operation deterministically with zero manual state.

**Design**

- `main.py` (stdlib only) discovers all `free-results.jsonl` files under the adapter directory, deduplicates by exact line, writes `results/free-results.jsonl`, and touches `state/S12.complete`.
- Follows the born-terminable standard (`presence.json`, thin `teardown.py`/`rebuild.py` wrappers over `toolshop/born-terminable/bt.py`).
- `battery.py` exercises the exact production behaviour via real subprocess invocation against synthetic adapter output.
- `manifest.json` satisfies all promotion-pipeline requirements.

The tool is deterministic, auditable, and eliminates the entire class of partial-manual state that previously existed for this step.
