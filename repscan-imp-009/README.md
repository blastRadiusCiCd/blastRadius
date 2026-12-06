# repscan-imp-009

This tool replaces the repeated manual passes matching the pattern `kind=draft subject=imp-009 fingerprint=c5f75d1ec88d50e1`.

It was instantiated after three costly occurrences (refill-20261129-222635-IMP-009, refill2-20261129-222852-IMP-009, tune-20261129-214425-IMP-009) that collectively spent $0.0215. The deterministic tool eliminates further repetition at zero marginal cost.

The tool consumes a GROK FEEDER CONTEXT PACKET + charter, enforces the exact file-section output format required by the charter, normalizes headers, guarantees presence of born-terminable components, and produces a production-ready artifact together with a scan report.

**Components**
- `manifest.json` — promotion pipeline metadata
- `repscan.py` — stdlib-only entry point implementing the canonical transformation
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable standard wrappers
- `battery.py` — live behavioural test exercising real input/output contract
- `README.md` — this file

All future IMP-009 draft work should invoke this tool instead of manual prompting.
