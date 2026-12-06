# ACL Mining Emitters

This tool provides a deterministic, born-terminable implementation that lands the six confirmed unlanded sources into ACL via standardized source emitters and records **S13**.

## What this tool replaces

It completely replaces the repeated `ladder-ratification-2026-11-29` subject=`acl-mining-emitters` pass shape (and all associated manual/grok passes).

## Sources emitted

- pool-queue-log events
- grok-management-log
- memory daily-log decisions
- Nova returns ledger
- ymfm on-node landing
- hook+cron histories

## Files

- `manifest.json` – promotion pipeline metadata
- `emit.py` – production entrypoint (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable lifecycle
- `battery.py` – exercises real emitter behaviour
- `acl_emission_manifest.json` – produced output

Run with: `python emit.py`
