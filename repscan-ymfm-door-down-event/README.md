# repscan-ymfm-door-down-event

This tool implements the deterministic replacement for the repeated
`ymfm-door-down-event` pattern (fingerprint=`66ece94ae372f948`).

It replaces the ad-hoc logic that previously appeared in:
- `door-watch-L3`
- `door-watch-L235`
- `door-watch-L282`

Callers should invoke this tool instead of duplicating the probe/check/fault-handling code.

See `manifest.json` for interface contract, inputs/outputs, and promotion pipeline configuration.
