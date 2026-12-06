# repscan-util-seat-heartbeat-none

This tool is the deterministic replacement for the repeated manual passes
`util-L8`, `util-L9`, `util-L10`, `util-L11`, and `util-L12`.

## Pattern Replaced

- **kind**: utilization-activity
- **subject**: util-seat-heartbeat-none
- **fingerprint**: 7e8062a1e49ae96e

**Occurrences replaced**: 138

The tool classifies matching records with `category: no_heartbeat`, marks them as processed, and guarantees identical behavior on every future occurrence.

Part of the phone promotion pipeline. Authored by grok.
