# pbi-keep-241

Deterministic parser that converts Power BI Report (PBIR) JSON into a structured property graph containing explicit layout coordinates for every visual and a complete bindings index.

## What this tool replaces
This tool fully replaces the repeated manual passes previously performed for backlog item **pbi-keep-241** (QUEUE:00000241 / Jewel packet-001). All ad-hoc parsing, coordinate extraction, and binding indexing work is now encapsulated in a single, testable, born-terminable tool.

## Files
- `manifest.json` – promotion pipeline metadata
- `pbir_to_graph.py` – entry script (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` – born-terminable lifecycle
- `battery.py` – live behaviour test exercising layout and bindings extraction
- `README.md` – this file

Acceptance is governed by the original completed spec JEWEL-SPEC-241.md.
