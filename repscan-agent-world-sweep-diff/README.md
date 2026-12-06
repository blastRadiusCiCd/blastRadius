# repscan-agent-world-sweep-diff

This tool deterministically replaces the repeated `agent-world-sweep-diff` operations (995 occurrences, fingerprint `bacbf1a15f1a70fe`) that were previously performed by hand inside paid coordinator agent activity ticks.

It implements a clean, stdlib-only recursive diff between two agent world state snapshots to feed the repetition scanner.

## Interface
- Inputs (in working directory): `before.json`, `after.json`
- Output: `diff.json` containing structured changes

See `manifest.json` for pipeline metadata and `battery.py` for verified behavior.
