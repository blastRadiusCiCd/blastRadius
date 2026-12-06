# repscan-kick-compact-tick

This tool provides a deterministic, born-terminable replacement for the repeated coordinator shape:

- **Kind**: kickrunner-activity
- **Subject**: kick-compact-tick
- **Fingerprint**: 97a8fc3a8f32afeb

It eliminates the 19 previously observed manual passes (digest-2026-11-29.log-L1, digest-2026-11-29.log-L8, digest-2026-11-29.log-L10, digest-2026-11-29.log-L12, digest-2026-11-29.log-L19, …).

The tool receives a kick event, performs a compaction followed by a tick, and emits structured success telemetry. Lifecycle management follows the born-terminable standard via thin wrappers over `toolshop/born_terminable/bt.py`. Results are routed to the phone destination per the manifest.

**Battery**: `battery.py` exercises real behavior with a representative payload.
