# repscan-rex-intake-alive-heartbeat

This tool replaces the repeated pattern:

`kind=rex-activity subject=rex-intake-alive-heartbeat fingerprint=e280070bb1889122`

**Statistics from latest pen OUTPUT snapshot**
- Occurrences: 473
- Source: repetition-scanner/rex-activity
- Example files: INTAKE-ALIVE-2026-11-28*.txt

The tool provides a deterministic, stdlib-only processor that validates the heartbeat, emits a clean `live-heartbeat` artifact, and routes to the phone destination per the manifest.

All future occurrences of this shape are now handled by this born-terminable tool instead of manual pen passes.
