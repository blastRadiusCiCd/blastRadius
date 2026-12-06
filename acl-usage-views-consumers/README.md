# acl-usage-views-consumers

This tool replaces all repeated `ladder-ratification-2026-11-29` passes
for `subject=acl-usage-views-consumers`.

It provides a deterministic, born-terminable implementation that migrates
and enforces ACL lens views for the eight confirmed consumers:

- weights updater
- autofeeder sources
- agents-panel FLARE counting
- scanner adapters
- grok spend records
- sentinel joins
- feed-sentinel state
- weights route-decisions

The tool is built to the born-terminable standard (bt-standard
sha256:c8a6cc92567f). It declares its full presence, tears down cleanly,
and rebuilds identically. All runtime behaviour is exercised by `battery.py`
and proven by the cycle test at promotion time.

Invocation follows the manifest exactly (`python3 acl_usage_views_consumers.py`).
