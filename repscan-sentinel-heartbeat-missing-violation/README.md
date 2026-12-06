# repscan-sentinel-heartbeat-missing-violation

This tool fully replaces the repeated manual pass shape:

- **kind**: sentinel-activity
- **subject**: sentinel-heartbeat-missing-violation
- **fingerprint**: 2875a6b35aa5f173

that previously required 139 proof-L1 through proof-L5 evaluations.

It provides a deterministic, stdlib-only decision engine that always routes genuine heartbeat-missing violations to immediate phone notification (per manifest `destinations`).

## Files

- `manifest.json` – promotion pipeline metadata
- `main.py` – entry point (deterministic processor)
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle
- `battery.py` – live behaviour test
- `decision.json` – produced output

Invoke via the manifest `invoke` field after placing a conforming `event.json`.

This tool was authored from charter tsb-05cd2f90.
