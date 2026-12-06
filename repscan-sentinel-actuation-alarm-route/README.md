# repscan-sentinel-actuation-alarm-route

This tool deterministically replaces the repeated `sentinel-activity` passes (278 occurrences) for:

- **subject**: `sentinel-actuation-alarm-route`
- **fingerprint**: `a1956eb6c9e42c63`

It implements production routing logic that examines the `actuation_level` (the L1, L2, …, L99, L100, L104 shape observed across prior passes) and emits a routing decision to `log`, `team`, or `phone`.

## Files

- `manifest.json` – promotion pipeline metadata (`author_seat: "grok"`, `destinations: ["phone"]`, `replaces` field)
- `main.py` – pure-stdlib entry point implementing the routing decision
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable standard wrappers
- `battery.py` – live tests exercising real behavior against the known sentinel shape
- `README.md` – this file

The tool eliminates further manual review of this specific sentinel pattern.
