# repscan-false-stop-stream-classification

This tool replaces the repeated manual Phoenix activity `false-stop-stream-classification` (fingerprint `ba47bea1785810c7`, 433 occurrences).

It implements a deterministic, stdlib-only classifier that applies the same heuristics previously performed by hand inside paid agent ticks.

## Contents

- `manifest.json` – promotion metadata
- `classify.py` – entry point (reads JSON on stdin, writes classification on stdout)
- `battery.py` – live behavioural test suite exercising real logic via subprocess
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle (per standard exemplar shape using __file__ ascent for bt.py location)

## Usage

```bash
cat input.json | python classify.py
```

See `battery.py` for concrete examples of expected input/output behaviour. All tests (happy path, edge cases, idempotence, presence validation, born-terminable cycle) run green against the real entrypoint.

**Author:** grok  
**Replaces:** false-stop-stream-classification  
**Destinations:** phone
