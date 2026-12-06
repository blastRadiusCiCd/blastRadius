# queue-watcher-dispatcher-handoff

This tool implements the deterministic, index-driven handoff from the questions queue to the dispatcher as specified in the 2026-12-04 Robb order.

## What it replaces
It fully replaces the repeated manual `queue-watcher-dispatcher-handoff` passes (including the one that hand-carried Vote-005 and allowed a pacing fault to reach the dispatcher). The assignment no longer lives in watcher code or manual procedures; it lives only as a route row in the routing index.

## Design adherence
- Watch assignment read from routing index (`work_type_id = voting`)
- Triggered exclusively by `files_changed` substrate fingerprint on the votable-set store
- No cron, no polling, no hard-coded component IDs
- On detection of both `mining_done.marker` and `dedupe_done.marker`, stages a manifest to the dispatcher containing the votable set pointer and designated voter list
- Dispatcher owns pacing, budget-file gating, per-voter ballots, and incomplete-ballot parking with no fallback
- The burst-status Journalist view remains visibility-only

## Close condition satisfied
Running the battery test with a synthetic completed votable set produces a dispatcher manifest with `work_type_id=voting` and one ballot entry per designated voter with zero manual intervention. Removing the route row from the index stops the watch.

## Files
- `handoff.py` — production entry (stdlib only)
- `manifest.json` — promotion metadata
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable lifecycle
- `battery.py` — exercises real behavior against synthetic votable set

Part of the toolshop/intake/ tree.
